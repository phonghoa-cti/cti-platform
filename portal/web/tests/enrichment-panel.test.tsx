import { cleanup, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { IocLookup } from "@/components/ioc-lookup";
import { sampleLookupSource, type EnrichmentResponse, type LookupDataSource, type LookupResponse } from "@/data/ioc-lookup";
import { createIocHttpDataSource, parseIocEnrichmentResponse } from "@/data/ioc-lookup-http";

// Dạng JSON của GET /api/ioc/enrichment (GIẢ LẬP, khớp portal_api/schemas.py::IocEnrichmentResponse).
const wire = {
  ioc: { type: "ipv4", value: "45.137.21.9", display: "45[.]137[.]21[.]9" },
  status: "ok",
  providers: [
    { provider: "virustotal", label: "VirusTotal", status: "ok", cached: false, message: "", facts: [{ key: "malicious", value: "12" }, { key: "engines", value: "94" }] },
    { provider: "shodan", label: "Shodan", status: "disabled", cached: false, message: "thiếu biến môi trường SHODAN_API_KEY", facts: [] },
  ],
  confirmations: ["VirusTotal"],
  score: { value: 72, level: "high", reason: "Lý do tổng hợp (có 1 xác nhận từ làm giàu: VirusTotal)", parts: { reliability: 0.75, confirmation: 0.75, freshness: 0.96, asset: 1 } },
};

const found: LookupResponse = {
  state: "result",
  input: "45.137.21.9",
  ioc: { type: "ipv4", value: "45.137.21.9", display: "45[.]137[.]21[.]9" },
  found: true,
  allowlisted: false,
  score: { value: 64, level: "medium", reason: "Hai nguồn tổng hợp xác nhận." },
  sources: [{ name: "Nguồn tổng hợp", firstSeen: "2026-12-10T00:00:00Z" }],
  related: { techniques: [], malware: [], actors: [] },
  enrichment: {},
  tlp: "TLP:GREEN",
};

function json(value: unknown, status = 200) {
  return new Response(JSON.stringify(value), { status, headers: { "Content-Type": "application/json" } });
}

async function lookupThenPanel(dataSource: LookupDataSource, value = "45.137.21.9") {
  const user = userEvent.setup();
  render(<IocLookup dataSource={dataSource} sourceMode="local-api" />);
  await user.type(screen.getByRole("textbox", { name: "IOC cần tra cứu" }), value);
  await user.click(screen.getByRole("button", { name: "Tra cứu" }));
  const panel = await screen.findByRole("region", { name: "Làm giàu" });
  return { user, panel };
}

describe("F03 enrichment wire contract", () => {
  it("parses the exact response and rejects extra or invalid fields", () => {
    const parsed = parseIocEnrichmentResponse(structuredClone(wire));
    expect(parsed.providers[0].facts).toEqual([{ key: "malicious", value: "12" }, { key: "engines", value: "94" }]);
    expect(parsed.score).toEqual({ value: 72, level: "high", reason: wire.score.reason });
    expect(() => parseIocEnrichmentResponse({ ...wire, tlp: "TLP:AMBER" })).toThrow();
    expect(() => parseIocEnrichmentResponse({ ...wire, status: "maybe" })).toThrow();
    expect(() => parseIocEnrichmentResponse({ ...wire, score: { ...wire.score, level: "low" } })).toThrow();
  });

  it("sends one same-origin GET per click and maps API errors", async () => {
    const fetcher = vi.fn()
      .mockResolvedValueOnce(json(wire))
      .mockResolvedValueOnce(json({ error: { code: "forbidden", message: "Không có quyền" } }, 403))
      .mockResolvedValueOnce(json({ error: { code: "lookup_unavailable", message: "Tạm thời lỗi" } }, 503));
    const source = createIocHttpDataSource({ fetcher });

    expect(await source.enrich!("45.137.21.9")).toMatchObject({ state: "result", status: "ok" });
    expect(fetcher).toHaveBeenCalledWith("/api/ioc/enrichment?value=45.137.21.9", expect.objectContaining({ method: "GET", credentials: "same-origin" }));
    expect(await source.enrich!("45.137.21.9")).toEqual({ state: "forbidden" });
    expect(await source.enrich!("45.137.21.9")).toEqual({ state: "unavailable" });
  });
});

describe("F03 enrichment panel on W02", () => {
  it("waits for an explicit, keyboard-reachable click before calling enrichment", async () => {
    const enrich = vi.fn(async (): Promise<EnrichmentResponse> => parseIocEnrichmentResponse(structuredClone(wire)));
    const { user, panel } = await lookupThenPanel({ lookup: vi.fn().mockResolvedValue(found), enrich });

    expect(enrich).not.toHaveBeenCalled();
    const button = within(panel).getByRole("button", { name: "Làm giàu ngay" });
    button.focus();
    await user.keyboard("{Enter}");

    expect(enrich).toHaveBeenCalledWith("45.137.21.9");
    const table = await within(panel).findByRole("table", { name: "Kết quả làm giàu theo nguồn" });
    const virustotal = within(table).getByRole("row", { name: /VirusTotal/ });
    expect(within(virustotal).getByText("Số engine báo độc")).toBeInTheDocument();
    expect(within(virustotal).getByText("12")).toBeInTheDocument();
    expect(within(table).getByRole("row", { name: /Shodan/ })).toHaveTextContent("Chưa bật");
    expect(within(panel).getByText("VirusTotal", { selector: "strong" })).toBeInTheDocument();
    expect(within(panel).getByRole("region", { name: "Điểm khi tính thêm làm giàu" })).toHaveTextContent("72 / 100");
  });

  it("shows IT the same no-data answer for a TLP-blocked IOC; analyst still sees the TLP reason", async () => {
    // GIẢ LẬP. portal_api trả cho IT đúng phản hồi "nguồn chưa có dữ liệu" (test Python so từng byte),
    // nên giao diện chỉ cần không để lộ chữ TLP ở phản hồi đó; analyst vẫn thấy blocked_tlp.
    const provider = (status: string, message: string) => ({ provider: "virustotal", label: "VirusTotal", status, cached: false, message, facts: [] });
    const body = (status: string, message: string) => ({ ioc: wire.ioc, status: "ok", providers: [provider(status, message)], confirmations: [], score: null });
    const texts: string[] = [];
    for (const response of [body("not_found", "nguồn chưa có dữ liệu về IOC này"), body("blocked_tlp", "Không gửi IOC này ra dịch vụ bên ngoài theo quy tắc TLP")]) {
      const enrich = vi.fn().mockResolvedValue(parseIocEnrichmentResponse(response));
      const { user, panel } = await lookupThenPanel({ lookup: vi.fn().mockResolvedValue({ state: "not-found" }), enrich });
      await user.click(within(panel).getByRole("button", { name: "Làm giàu ngay" }));
      await within(panel).findByRole("table", { name: "Kết quả làm giàu theo nguồn" });
      texts.push(panel.textContent ?? "");
      cleanup();
    }

    expect(texts[0]).toContain("Nguồn chưa có dữ liệu");
    expect(texts[0]).not.toMatch(/TLP/);
    expect(texts[1]).toContain("Không gửi ra ngoài (TLP)");
  });

  it("says enrichment is not enabled without raising an error", async () => {
    const enrich = vi.fn().mockResolvedValue({ state: "result", status: "disabled", providers: [], confirmations: [], score: null });
    const { user, panel } = await lookupThenPanel({ lookup: vi.fn().mockResolvedValue({ state: "not-found" }), enrich });

    await user.click(within(panel).getByRole("button", { name: "Làm giàu ngay" }));

    expect(await within(panel).findByText(/Làm giàu chưa bật/)).toBeInTheDocument();
    expect(within(panel).queryByRole("alert")).not.toBeInTheDocument();
  });

  it("announces an enrichment failure and resets for the next lookup", async () => {
    const enrich = vi.fn().mockResolvedValue({ state: "unavailable" });
    const { user, panel } = await lookupThenPanel({ lookup: vi.fn().mockResolvedValue(found), enrich });

    await user.click(within(panel).getByRole("button", { name: "Làm giàu ngay" }));
    expect(await within(panel).findByRole("alert")).toHaveTextContent("Không làm giàu được");

    await user.click(screen.getByRole("button", { name: "Tra cứu" }));
    const fresh = await screen.findByRole("region", { name: "Làm giàu" });
    expect(within(fresh).queryByRole("alert")).not.toBeInTheDocument();
  });

  it("is not shown for sources without enrichment or for invalid input", async () => {
    const user = userEvent.setup();
    render(<IocLookup dataSource={{ lookup: vi.fn().mockResolvedValue(found) }} />);
    await user.type(screen.getByRole("textbox", { name: "IOC cần tra cứu" }), "45.137.21.9");
    await user.click(screen.getByRole("button", { name: "Tra cứu" }));
    await screen.findByRole("region", { name: "Kết quả tra cứu" });
    expect(screen.queryByRole("region", { name: "Làm giàu" })).not.toBeInTheDocument();
  });

  it("sample source labels its enrichment as synthetic data", async () => {
    const result = await sampleLookupSource.enrich!("hxxp://Evil[.]COM/a");
    expect(result).toMatchObject({ state: "result", status: "ok", confirmations: ["VirusTotal"] });
    expect(result.state === "result" && result.score?.reason).toContain("dữ liệu mẫu");
    expect(await sampleLookupSource.enrich!("unknown.example")).toMatchObject({ status: "disabled" });
  });
});
