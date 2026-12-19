import { parseApiError, readApiJson } from "@/data/ioc-lookup-http";

export type ExportFile = { path: string; filename: string };
export type ExportErrorKind = "authentication-required" | "forbidden" | "invalid" | "unavailable";
export const BLOCKLIST_TYPES = ["ipv4", "domain", "url", "hash"] as const;
export type BlocklistType = typeof BLOCKLIST_TYPES[number];
/** Collection TAXII duy nhất của F07: UUIDv5 cố định trong `portal_api/export_api.py` (`COLLECTION_ID`). */
export const TAXII_COLLECTION_ID = "3a892cfa-9587-5c8d-ac1e-9f98db4a1033";

type Fetcher = (input: RequestInfo | URL, init?: RequestInit) => Promise<Response>;

/** Đường dẫn F07; `minScore` rỗng nghĩa là dùng ngưỡng mặc định của máy chủ. */
export function exportFiles(minScore: string): Record<string, ExportFile> {
  const score = minScore ? `min_score=${encodeURIComponent(minScore)}` : "";
  const query = (type?: BlocklistType) => {
    const parts = [type ? `type=${type}` : "", score].filter(Boolean);
    return parts.length ? `?${parts.join("&")}` : "";
  };
  return {
    ...Object.fromEntries(BLOCKLIST_TYPES.map((type) => [type, {
      path: `/api/export/blocklist.txt${query(type)}`,
      filename: `phonghoa-blocklist-${type}.txt`,
    }])),
    csv: { path: `/api/export/blocklist.csv${query()}`, filename: "phonghoa-blocklist.csv" },
    suricata: { path: `/api/export/suricata.rules${query()}`, filename: "phonghoa.rules" },
    sigma: { path: `/api/export/sigma.yml${query()}`, filename: "phonghoa-sigma.yml" },
  };
}

function save(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  try {
    link.href = url;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
  } finally {
    link.remove();
    window.setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
}

/** Tải một tệp F07 cùng origin; lỗi API được đổi thành thông báo thay vì tải về tệp JSON lỗi. */
export async function downloadExport(
  file: ExportFile,
  fetcher: Fetcher = globalThis.fetch.bind(globalThis),
): Promise<ExportErrorKind | null> {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 60_000);
  try {
    const response = await fetcher(file.path, {
      method: "GET",
      credentials: "same-origin",
      cache: "no-store",
      redirect: "error",
      signal: controller.signal,
    });
    if (response.status === 200) {
      save(await response.blob(), file.filename);
      return null;
    }
    const { code } = parseApiError(await readApiJson(response, controller.signal));
    if (response.status === 401 && code === "authentication_required") return "authentication-required";
    if (response.status === 403 && code === "forbidden") return "forbidden";
    if (response.status === 422) return "invalid";
    return "unavailable";
  } catch {
    return "unavailable";
  } finally {
    clearTimeout(timeout);
  }
}
