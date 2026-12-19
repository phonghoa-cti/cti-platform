import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ExportApp } from "@/components/export-app";
import { TAXII_COLLECTION_ID, exportFiles } from "@/data/export";

function text(body: string, status = 200) {
  return new Response(body, { status, headers: { "Content-Type": "text/plain" } });
}

function json(value: unknown, status: number) {
  return new Response(JSON.stringify(value), { status, headers: { "Content-Type": "application/json" } });
}

beforeEach(() => {
  URL.createObjectURL = vi.fn(() => "blob:phonghoa");
  URL.revokeObjectURL = vi.fn();
  vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => undefined);
});

afterEach(() => vi.restoreAllMocks());

describe("F07 export page", () => {
  it("builds F07 paths with and without a score threshold", () => {
    expect(exportFiles("").ipv4.path).toBe("/api/export/blocklist.txt?type=ipv4");
    expect(exportFiles("75").csv.path).toBe("/api/export/blocklist.csv?min_score=75");
    expect(exportFiles("75").hash.path).toBe("/api/export/blocklist.txt?type=hash&min_score=75");
    expect(exportFiles("").sigma.path).toBe("/api/export/sigma.yml");
  });

  it("downloads a blocklist with one same-origin GET and reports success", async () => {
    const fetcher = vi.fn().mockResolvedValue(text("45.137.21.9\n"));
    const user = userEvent.setup();
    render(<ExportApp fetcher={fetcher} />);

    await user.click(screen.getByRole("button", { name: "TXT · IPv4" }));

    expect(fetcher).toHaveBeenCalledWith("/api/export/blocklist.txt?type=ipv4", expect.objectContaining({ method: "GET", credentials: "same-origin" }));
    expect(await screen.findByText("Đã tải TXT · IPv4.")).toBeInTheDocument();
    expect(HTMLAnchorElement.prototype.click).toHaveBeenCalledTimes(1);
  });

  it("validates the threshold before calling the API", async () => {
    const fetcher = vi.fn().mockResolvedValue(text("alert ip ..."));
    const user = userEvent.setup();
    render(<ExportApp fetcher={fetcher} />);
    const input = screen.getByRole("textbox", { name: "Ngưỡng điểm tối thiểu" });

    await user.type(input, "5");
    expect(input).toHaveAttribute("aria-invalid", "true");
    expect(screen.getByText("Ngưỡng phải là số nguyên từ 20 đến 100.")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Luật Suricata" })).toBeDisabled();

    await user.type(input, "0");
    await user.click(screen.getByRole("button", { name: "Luật Suricata" }));
    expect(fetcher).toHaveBeenCalledWith("/api/export/suricata.rules?min_score=50", expect.anything());
  });

  it("turns API errors into a readable alert instead of saving an error file", async () => {
    const fetcher = vi.fn().mockResolvedValue(json({ error: { code: "forbidden", message: "Không có quyền" } }, 403));
    const user = userEvent.setup();
    render(<ExportApp fetcher={fetcher} />);

    await user.click(screen.getByRole("button", { name: "Luật Sigma" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("Không tải được Luật Sigma: tài khoản chưa được cấp quyền xuất dữ liệu");
    expect(HTMLAnchorElement.prototype.click).not.toHaveBeenCalled();
  });

  it("documents TAXII 2.1 settings and is operable from the keyboard", async () => {
    const fetcher = vi.fn().mockResolvedValue(text("type,value\n"));
    const user = userEvent.setup();
    render(<ExportApp fetcher={fetcher} />);

    const taxii = screen.getByRole("table", { name: "Thông số kết nối TAXII 2.1" });
    expect(within(taxii).getByText(TAXII_COLLECTION_ID)).toBeInTheDocument();
    expect(within(taxii).getByText("application/taxii+json;version=2.1")).toBeInTheDocument();
    expect(within(taxii).getByText(/\/taxii2\/$/)).toBeInTheDocument();
    // Máy kéo dữ liệu dùng service token (vai export), không dùng danh tính người có vai IT/Analyst/Admin.
    expect(screen.getByText(/service token của Cloudflare Access/)).toHaveTextContent("CF-Access-Client-Secret");
    expect(document.body).not.toHaveTextContent(/vai IT, Analyst/);
    expect(screen.getByRole("navigation", { name: "Điều hướng chính" })).toBeInTheDocument();

    const input = screen.getByRole("textbox", { name: "Ngưỡng điểm tối thiểu" });
    while (document.activeElement !== input) await user.tab();
    await user.tab();
    expect(document.activeElement).toBe(screen.getByRole("button", { name: "TXT · IPv4" }));
    const csv = screen.getByRole("button", { name: "CSV · mọi loại" });
    while (document.activeElement !== csv) await user.tab();
    await user.keyboard("{Enter}");
    expect(fetcher).toHaveBeenCalledWith("/api/export/blocklist.csv", expect.anything());

    await user.click(screen.getByRole("button", { name: "English" }));
    expect(screen.getByRole("heading", { level: 1, name: "Data export" })).toBeInTheDocument();
  });
});
