"""Allowlist: những IOC KHÔNG được chặn dù có nguồn báo xấu.

Ví dụ: một báo cáo nhắc "mã độc kiểm tra mạng bằng cách ping 8.8.8.8". Nếu đưa 8.8.8.8
(DNS của Google) vào blocklist, cả công ty mất mạng. Allowlist ngăn chuyện đó.

Lưu ý quan trọng với URL: kẻ tấn công hay giấu mã độc trên dịch vụ hợp pháp
(github.com, drive.google.com...). Vì vậy URL chỉ được coi là "an toàn" khi
trỏ đúng trang chủ của tên miền trong allowlist; một URL có đường dẫn cụ thể
trên github.com vẫn có thể là IOC thật.
"""

from __future__ import annotations

import ipaddress
from collections.abc import Iterable
from pathlib import Path
from urllib.parse import urlsplit

from phonghoa_core.ioc import Ioc, IocType

DEFAULT_DOMAINS = {
    "google.com",
    "googleapis.com",
    "gstatic.com",
    "youtube.com",
    "microsoft.com",
    "windows.net",
    "windowsupdate.com",
    "office.com",
    "live.com",
    "apple.com",
    "icloud.com",
    "amazonaws.com",
    "cloudflare.com",
    "akamai.net",
    "github.com",
    "githubusercontent.com",
    "facebook.com",
    "zalo.me",
}
DEFAULT_NETWORKS = {
    "8.8.8.8/32",
    "8.8.4.4/32",
    "1.1.1.1/32",
    "1.0.0.1/32",
    "9.9.9.9/32",
    "2001:4860:4860::8888/128",
    "2606:4700:4700::1111/128",
}

# Máy quét nghiên cứu hợp pháp: chỉ chép nguyên văn dải IP do chính đơn vị vận hành công bố. Dải đổi theo thời
# gian nên cần tải lại và so định kỳ. Máy quét không tấn công, nhưng IP vẫn hay lọt vào blacklist tổng hợp.
# https://docs.censys.com/docs/opt-out-of-data-collection (trang cập nhật 28/10/2026, lấy 22/12/2026).
CENSYS_NETWORKS = {
    "66.132.148.0/24",
    "66.132.153.0/24",
    "66.132.159.0/24",
    "66.132.172.0/24",
    "66.132.186.0/24",
    "66.132.195.0/24",
    "66.132.224.0/24",
    "162.142.125.0/24",
    "167.94.138.0/24",
    "167.94.145.0/24",
    "167.94.146.0/24",
    "167.248.133.0/24",
    "199.45.154.0/24",
    "199.45.155.0/24",
    "206.168.34.0/24",
    "206.168.35.0/24",
    "2602:80d:1000:b0cc:e::/80",
    "2602:80d:1003::/112",
    "2602:80d:1004::/112",
    "2620:96:e000:b0cc:e::/80",
}
# https://scanner.modat.io/ipv4.txt (trang https://scanner.modat.io/ dẫn tới; lấy 22/12/2026).
MODAT_NETWORKS = {
    "23.111.14.183/32",
    "23.111.14.184/29",
    "23.111.14.192/32",
    "31.14.32.4/30",
    "31.14.32.8/32",
    "85.217.140.0/28",
    "85.217.140.16/30",
    "85.217.140.20/32",
    "85.217.140.22/31",
    "85.217.140.24/31",
    "85.217.140.26/32",
    "85.217.140.28/30",
    "85.217.140.32/28",
    "85.217.140.48/30",
    "85.217.140.52/31",
    "85.217.140.54/32",
    "85.217.149.0/27",
    "85.217.149.32/30",
    "85.217.149.36/32",
    "85.217.149.38/31",
    "85.217.149.40/29",
    "85.217.149.48/28",
    "85.217.149.64/29",
    "85.217.149.72/31",
    "85.217.149.74/32",
    "142.91.102.186/31",
    "212.73.148.0/28",
    "212.73.148.16/29",
    "212.73.148.24/30",
    "212.73.148.28/32",
    "212.73.148.30/31",
    "212.73.148.32/28",
    "212.73.148.48/30",
    "212.73.148.52/32",
}


class Allowlist:
    def __init__(self, domains: Iterable[str] = (), networks: Iterable[str] = ()) -> None:
        self.domains = {d.strip().lower().rstrip(".") for d in domains if d.strip()}
        self.networks = [ipaddress.ip_network(n.strip()) for n in networks if n.strip()]

    @classmethod
    def default(cls) -> Allowlist:
        return cls(DEFAULT_DOMAINS, DEFAULT_NETWORKS | CENSYS_NETWORKS | MODAT_NETWORKS)

    @classmethod
    def from_file(cls, path: str | Path) -> Allowlist:
        """Mỗi dòng một tên miền hoặc dải IP (CIDR). Dòng bắt đầu bằng # là chú thích."""
        domains, networks = [], []
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            line = line.split("#", 1)[0].strip()
            if not line:
                continue
            try:
                ipaddress.ip_network(line)
                networks.append(line)
            except ValueError:
                domains.append(line)
        return cls(domains, networks)

    def add_domain(self, domain: str) -> None:
        self.domains.add(domain.strip().lower().rstrip("."))

    def contains(self, ioc: Ioc) -> bool:
        if ioc.type in (IocType.IPV4, IocType.IPV6):
            ip = ipaddress.ip_address(ioc.value)
            return any(ip in net for net in self.networks)
        if ioc.type is IocType.DOMAIN:
            return self._domain_listed(ioc.value)
        if ioc.type is IocType.EMAIL:
            return self._domain_listed(ioc.value.rsplit("@", 1)[-1])
        if ioc.type is IocType.URL:
            parts = urlsplit(ioc.value)
            is_homepage = parts.path in ("", "/") and not parts.query
            return is_homepage and self._domain_listed(parts.hostname or "")
        return False  # hash không bao giờ nằm trong allowlist theo tên miền

    def _domain_listed(self, domain: str) -> bool:
        """'mail.google.com' khớp với 'google.com', nhưng 'evilgoogle.com' thì không."""
        return any(domain == d or domain.endswith("." + d) for d in self.domains)
