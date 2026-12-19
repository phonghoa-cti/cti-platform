"""B48: Malware/Intrusion-Set/Attack-Pattern + quan hệ `indicates` từ Feodo và CERT-FR, tới dashboard F06.

Chạy ngoại tuyến: fixture GIẢ LẬP của Feodo/CERT-FR, OpenCTI giả lập bằng GraphQL fixture (FakeOpenCti).
"""

import json
from pathlib import Path

import pytest
from stix2validator import ValidationOptions, validate_instance

from connectors.certfr.src.parse import parse_links as certfr_links
from connectors.feodo.src.parse import malware_name
from connectors.feodo.src.parse import parse_links as feodo_links
from connectors.scheduler import run as scheduler
from connectors.scheduler.jobs import JOBS, Job
from connectors.scheduler.relations import Link, add_links
from connectors.scheduler.tests.test_opencti import FakeOpenCti, step
from connectors.scheduler.tests.test_scheduler import NOW, config
from phonghoa_core import normalize
from phonghoa_core.dedup import Sighting, build_bundle, indicator_id, merge, stix_id
from portal_api.tests import test_w02_ioc_api as w02_test_api
from portal_api.tests.test_dashboard_api import _client, _get

ROOT = Path(__file__).resolve().parents[2]
FEODO = ROOT / "feodo" / "tests" / "fixtures" / "feodo_synthetic.json"
CERTFR = ROOT / "certfr" / "tests" / "fixtures" / "certfr_synthetic.json"
ENTITY_TYPES = {"malware": "Malware", "intrusion-set": "Intrusion-Set", "attack-pattern": "Attack-Pattern"}


@pytest.fixture(scope="session")
def rsa_keys():
    return w02_test_api.rsa_keys.__wrapped__()


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("Heodo", "Emotet"),
        (" QBOT ", "QakBot"),
        ("quakbot", "QakBot"),
        ("BazarBackdoor", "BazarLoader"),
        ("Pikabot", "Pikabot"),  # không có trong bảng: giữ như feed ghi
        ("", None),
        (None, None),
        (42, None),
        ("<script>", None),
    ],
)
def test_feodo_malware_name_is_normalized_or_rejected(raw, expected):
    assert malware_name(raw) == expected


def test_feodo_links_each_valid_ip_to_its_malware_field_once():
    links = feodo_links(FEODO.read_bytes())

    # Hai dòng cùng IP chỉ cho một liên kết; IP nội bộ, IP hỏng, dòng thiếu first_seen bị bỏ.
    assert [(link.ioc.value, link.kind, link.name) for link in links] == [
        ("45.137.21.9", "malware", "SyntheticBot"),
        ("91.215.85.17", "malware", "SyntheticBot"),
    ]


def test_certfr_links_only_event_galaxies_with_known_kind():
    links = certfr_links(CERTFR.read_bytes())

    entities = {(link.kind, link.name, link.mitre_id) for link in links}
    assert entities == {
        ("malware", "SyntheticLoader", ""),
        ("intrusion-set", "Synthetic Group", ""),
        ("attack-pattern", "Spearphishing Attachment", "T1566.001"),
    }  # kỹ thuật thiếu mã ATT&CK và tag không phải galaxy bị bỏ
    assert len(links) == 7 * 3  # 7 IOC của sự kiện 1; sự kiện amber+strict và uuid lạ không có liên kết


def test_certfr_event_without_galaxy_has_no_links():
    data = json.loads(CERTFR.read_text(encoding="utf-8"))
    event = data["events"][0]["Event"]
    event["Tag"] = [{"name": "tlp:clear"}]
    del event["Galaxy"]

    assert certfr_links(json.dumps(data).encode()) == ()


def _bundle(*values: str) -> dict:
    seen = NOW
    sightings = [Sighting(normalize(value), "a", 0.8, seen, seen) for value in values]
    return build_bundle(merge(sightings))


def test_add_links_uses_opencti_ids_and_skips_iocs_not_in_bundle():
    ip = normalize("45.137.21.9")
    links = [
        Link(ip, "malware", "Emotet"),
        Link(ip, "malware", "emotet"),  # cùng họ, khác hoa/thường -> một object, một quan hệ
        Link(ip, "attack-pattern", "Phishing", "T1566"),
        Link(normalize("91.215.85.17"), "malware", "QakBot"),  # IOC không có trong bundle
    ]

    first = add_links(_bundle("45.137.21.9"), links)
    again = add_links(_bundle("45.137.21.9"), list(reversed(links)))

    by_type: dict[str, list] = {}
    for item in first["objects"]:
        by_type.setdefault(item["type"], []).append(item)
    malware_id = stix_id("malware", {"name": "emotet"})  # = pycti Malware.generate_id("Emotet")
    assert [item["id"] for item in by_type["malware"]] == [malware_id]
    assert by_type["attack-pattern"][0]["id"] == stix_id("attack-pattern", {"x_mitre_id": "T1566"})
    assert by_type["attack-pattern"][0]["x_mitre_id"] == "T1566"
    assert {(r["source_ref"], r["target_ref"]) for r in by_type["relationship"]} == {
        (indicator_id(ip), malware_id),
        (indicator_id(ip), by_type["attack-pattern"][0]["id"]),
    }
    assert {item["id"] for item in first["objects"]} == {item["id"] for item in again["objects"]}
    assert validate_instance(first, ValidationOptions(version="2.1", enforce_refs=True)).is_valid
    assert add_links(_bundle("45.137.21.9"), []) == _bundle("45.137.21.9")


class FakeOpenCtiWithRelations(FakeOpenCti):
    """Như FakeOpenCti, nhưng nhớ thêm SDO và quan hệ, trả `stixCoreRelationships` của Indicator."""

    def __init__(self) -> None:
        super().__init__()
        self.objects: dict[str, dict] = {}

    def query(self, gql: str, variables: dict | None = None) -> dict:
        if "stixBundlePush" in gql:
            self.objects.update({item["id"]: item for item in json.loads(variables["bundle"])["objects"]})
        return super().query(gql, variables)

    def _markings(self, item: dict) -> list[dict]:
        refs = item.get("object_marking_refs", [])
        return [{"definition_type": "TLP", "definition": self.markings[ref]} for ref in refs]

    def _node(self, item: dict) -> dict:
        edges = []
        for relation in self.objects.values():
            if relation["type"] == "relationship" and relation["source_ref"] == item["id"]:
                target = self.objects[relation["target_ref"]]
                to = {
                    "entity_type": ENTITY_TYPES[target["type"]],
                    "name": target["name"],
                    "x_mitre_id": target.get("x_mitre_id"),
                    "objectMarking": self._markings(target),
                }
                edges.append({"node": {"objectMarking": self._markings(relation), "to": to}})
        return {**super()._node(item), "stixCoreRelationships": {"edges": edges}}


def test_feodo_and_certfr_fixtures_reach_dashboard_malware_actor_and_attack_blocks(
    tmp_path, rsa_keys, monkeypatch
):
    # Chạy "live" trên fixture để Indicator không mang nhãn synthetic (sync bỏ nhãn này).
    jobs = {
        name: Job(lambda _v, _d, path=path: (path.read_bytes(), {}), JOBS[name].parse, merges=True)
        for name, path in (("feodo", FEODO), ("certfr", CERTFR))
    }
    fake, snapshot = FakeOpenCtiWithRelations(), tmp_path / "f07.json"
    results = scheduler.run_once(
        config(*jobs), tmp_path / "state", live=True, now=NOW, jobs=jobs, after=step(fake, snapshot)
    )
    assert results["opencti_publish"] == "published" and results["opencti_sync"] == "ok"
    bundle = json.loads((tmp_path / "state" / "bundles" / "merged-iocs.json").read_text("utf-8"))
    assert {item["name"] for item in bundle["objects"] if item["type"] == "malware"} == {
        "SyntheticBot",
        "SyntheticLoader",
    }
    targets = {item["target_ref"] for item in bundle["objects"] if item["type"] == "relationship"}
    assert stix_id("malware", {"name": "syntheticbot"}) in targets

    iocs = _get(_client(tmp_path, rsa_keys, monkeypatch, snapshot=snapshot), rsa_keys).json()["iocs"]

    assert iocs["malware"] == [{"name": "SyntheticLoader", "count": 6}, {"name": "SyntheticBot", "count": 2}]
    assert iocs["actors"] == [{"name": "Synthetic Group", "count": 6}]
    assert [(item["technique"], item["tactic"], item["count"]) for item in iocs["techniques"]] == [
        ("T1566.001", "initial-access", 6)
    ]  # 7 IOC CERT-FR trừ 8.8.8.8 (allowlist)
