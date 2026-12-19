export type LookupLevel = "low" | "medium" | "high";
export type LookupTlp = "TLP:CLEAR" | "TLP:GREEN" | "TLP:AMBER" | "TLP:AMBER+STRICT" | "TLP:RED";
export type LookupIocType = "ipv4" | "ipv6" | "domain" | "url" | "email" | "md5" | "sha1" | "sha256" | "hash";
/** Nguồn API tự báo qua header `X-Phonghoa-Data-Source`; vắng thì giao diện không khẳng định nguồn nào. */
export type LookupDataOrigin = "snapshot" | "fixture";
export type LookupScoreParts = { reliability: number; confirmation: number; freshness: number; asset: number };

export type LookupResult = {
  state: "result";
  input: string;
  ioc: { type: LookupIocType; value: string; display: string };
  found: boolean;
  allowlisted: boolean;
  score: { value: number; level: LookupLevel; reason: string; parts?: LookupScoreParts | null } | null;
  sources: { name: string; firstSeen: string; lastSeen?: string; tlp?: LookupTlp }[];
  related: { techniques: string[]; malware: string[]; actors: string[] };
  enrichment: { country?: string; asn?: string; detections?: string };
  assetMatch?: { matched: boolean; assets: string[] };
  tlp: LookupTlp;
  dataSource?: LookupDataOrigin;
};

export type LookupResponse = LookupResult | {
  state: "not-found" | "invalid" | "private-ip" | "unavailable" | "forbidden" | "authentication-required";
  assetMatch?: { matched: boolean; assets: string[] };
  dataSource?: LookupDataOrigin;
};

export type EnrichmentProviderStatus = "ok" | "not_found" | "disabled" | "blocked_tlp" | "rate_limited" | "error";
export type EnrichmentProvider = {
  provider: string;
  label: string;
  status: EnrichmentProviderStatus;
  cached: boolean;
  message: string;
  facts: { key: string; value: string }[];
};
export type EnrichmentResult = {
  state: "result";
  status: "ok" | "disabled" | "allowlisted";
  providers: EnrichmentProvider[];
  confirmations: string[];
  score: { value: number; level: LookupLevel; reason: string } | null;
};
export type EnrichmentResponse = EnrichmentResult | {
  state: "invalid" | "private-ip" | "unavailable" | "forbidden" | "authentication-required";
};

export interface LookupDataSource {
  lookup(value: string): Promise<LookupResponse>;
  /** Khối "Làm giàu" (F03); chỉ gọi khi người dùng bấm vì mỗi lần gọi tính vào hạn mức API. */
  enrich?(value: string): Promise<EnrichmentResponse>;
}

const fixtures: Readonly<Record<string, LookupResult>> = {
  "hxxp://Evil[.]COM/a": {
    state: "result",
    input: "hxxp://Evil[.]COM/a",
    ioc: { type: "url", value: "http://evil.com/a", display: "hxxp://evil[.]com/a" },
    found: true,
    allowlisted: false,
    score: { value: 78, level: "high", reason: "Ba nguồn tổng hợp xác nhận IOC trong khoảng thời gian gần đây." },
    sources: [
      { name: "Nguồn CTI tổng hợp A", firstSeen: "2026-10-20T08:00:00+07:00" },
      { name: "Nguồn CTI tổng hợp B", firstSeen: "2026-10-21T09:30:00+07:00" },
      { name: "Báo cáo tổng hợp nội bộ", firstSeen: "2026-10-22T13:15:00+07:00" },
    ],
    related: { techniques: ["T1566.001"], malware: ["Họ mã độc mẫu"], actors: [] },
    enrichment: { country: "NL", asn: "AS64500", detections: "12/90" },
    tlp: "TLP:GREEN",
  },
  "allowlisted.example": {
    state: "result",
    input: "allowlisted.example",
    ioc: { type: "domain", value: "allowlisted.example", display: "allowlisted[.]example" },
    found: true,
    allowlisted: true,
    score: { value: 0, level: "low", reason: "Fixture xác định đây là hạ tầng hợp pháp trong allowlist." },
    sources: [],
    related: { techniques: [], malware: [], actors: [] },
    enrichment: {},
    tlp: "TLP:CLEAR",
  },
};

// GIẢ LẬP: phản hồi làm giàu mẫu cho fixture URL; giá trị khác minh họa trạng thái "chưa bật".
const sampleEnrichment: EnrichmentResult = {
  state: "result",
  status: "ok",
  providers: [{
    provider: "virustotal",
    label: "VirusTotal",
    status: "ok",
    cached: true,
    message: "",
    facts: [
      { key: "malicious", value: "12" },
      { key: "suspicious", value: "2" },
      { key: "engines", value: "90" },
      { key: "last_analysis", value: "2026-10-22" },
    ],
  }],
  confirmations: ["VirusTotal"],
  score: { value: 81, level: "high", reason: "Ba nguồn tổng hợp và VirusTotal xác nhận IOC (dữ liệu mẫu)." },
};

export const sampleLookupSource: LookupDataSource = {
  async lookup(value) {
    if (value.length === 0 || value.trim().length === 0) return { state: "invalid" };
    return Object.hasOwn(fixtures, value) ? fixtures[value] : { state: "not-found" };
  },
  async enrich(value) {
    if (value === "hxxp://Evil[.]COM/a") return sampleEnrichment;
    return { state: "result", status: "disabled", providers: [], confirmations: [], score: null };
  },
};
