import sample from "@/data/fixtures/f06-dashboard.json";
import { parseApiError, readApiJson } from "@/data/ioc-lookup-http";

export const DASHBOARD_TYPES = ["ip", "domain", "url", "hash", "email"] as const;
export const ATTACK_TACTICS = [
  "reconnaissance", "resource-development", "initial-access", "execution", "persistence", "privilege-escalation",
  "defense-evasion", "credential-access", "discovery", "lateral-movement", "collection", "command-and-control",
  "exfiltration", "impact", "other",
] as const;

export type DashboardType = typeof DASHBOARD_TYPES[number];
export type AttackTactic = typeof ATTACK_TACTICS[number];
export type DashboardCount = { name: string; count: number };
export type DashboardDay = { date: string } & Record<DashboardType, number>;
export type DashboardTechnique = { technique: string; tactic: AttackTactic; count: number };
export type DashboardIocs = {
  generated_at: string;
  window_days: number;
  total: number;
  high: number;
  max_score: number;
  new_24h: number;
  by_type: { type: DashboardType; count: number }[];
  by_source: DashboardCount[];
  timeline: DashboardDay[];
  malware: DashboardCount[];
  actors: DashboardCount[];
  techniques: DashboardTechnique[];
};
export type DashboardCves = { has_technologies: boolean; matched: number; kev: number; top: { cve_id: string; title: string; kev: boolean; priority: number }[] };
export type Dashboard = { iocs: DashboardIocs | null; cves: DashboardCves | null };
export type DashboardErrorKind = "authentication-required" | "forbidden" | "unavailable";

export class DashboardError extends Error {
  constructor(readonly kind: DashboardErrorKind) {
    super(kind);
  }
}

export interface DashboardProvider {
  load(): Promise<Dashboard>;
}

class InvalidDashboard extends Error {}

function object(value: unknown, keys: readonly string[]): Record<string, unknown> {
  if (typeof value !== "object" || value === null || Array.isArray(value)) throw new InvalidDashboard();
  const actual = Object.keys(value).sort();
  if (actual.join() !== [...keys].sort().join()) throw new InvalidDashboard();
  return value as Record<string, unknown>;
}

function count(value: unknown, minimum = 0): number {
  if (typeof value !== "number" || !Number.isSafeInteger(value) || value < minimum) throw new InvalidDashboard();
  return value;
}

function text(value: unknown, maximum: number, pattern?: RegExp): string {
  if (typeof value !== "string" || value.length === 0 || Array.from(value).length > maximum
    || (pattern && !pattern.test(value))) throw new InvalidDashboard();
  return value;
}

function list<T>(value: unknown, maximum: number, item: (entry: unknown) => T): T[] {
  if (!Array.isArray(value) || value.length > maximum) throw new InvalidDashboard();
  return value.map(item);
}

function oneOf<const T extends readonly string[]>(value: unknown, allowed: T): T[number] {
  if (typeof value !== "string" || !allowed.includes(value)) throw new InvalidDashboard();
  return value as T[number];
}

const named = (entry: unknown): DashboardCount => {
  const raw = object(entry, ["name", "count"]);
  return { name: text(raw.name, 128), count: count(raw.count) };
};

function parseIocs(value: unknown): DashboardIocs {
  const raw = object(value, [
    "generated_at", "window_days", "total", "high", "max_score", "new_24h", "by_type", "by_source", "timeline", "malware", "actors", "techniques",
  ]);
  return {
    generated_at: text(raw.generated_at, 40, /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?Z$/),
    window_days: count(raw.window_days, 1),
    total: count(raw.total),
    high: count(raw.high),
    max_score: count(raw.max_score),
    new_24h: count(raw.new_24h),
    by_type: list(raw.by_type, 5, (entry) => {
      const item = object(entry, ["type", "count"]);
      return { type: oneOf(item.type, DASHBOARD_TYPES), count: count(item.count) };
    }),
    by_source: list(raw.by_source, 10, named),
    timeline: list(raw.timeline, 90, (entry) => {
      const day = object(entry, ["date", ...DASHBOARD_TYPES]);
      return {
        date: text(day.date, 10, /^\d{4}-\d{2}-\d{2}$/),
        ip: count(day.ip), domain: count(day.domain), url: count(day.url), hash: count(day.hash), email: count(day.email),
      };
    }),
    malware: list(raw.malware, 10, named),
    actors: list(raw.actors, 10, named),
    techniques: list(raw.techniques, 200, (entry) => {
      const item = object(entry, ["technique", "tactic", "count"]);
      return { technique: text(item.technique, 128), tactic: oneOf(item.tactic, ATTACK_TACTICS), count: count(item.count) };
    }),
  };
}

function parseCves(value: unknown): DashboardCves {
  const raw = object(value, ["has_technologies", "matched", "kev", "top"]);
  if (typeof raw.has_technologies !== "boolean") throw new InvalidDashboard();
  return {
    has_technologies: raw.has_technologies,
    matched: count(raw.matched),
    kev: count(raw.kev),
    top: list(raw.top, 5, (entry) => {
      const item = object(entry, ["cve_id", "title", "kev", "priority"]);
      if (typeof item.kev !== "boolean") throw new InvalidDashboard();
      return { cve_id: text(item.cve_id, 64, /^CVE-\d{4}-\d{4,}$/), title: text(item.title, 300), kev: item.kev, priority: count(item.priority, 1) };
    }),
  };
}

/** Parser exact cho `GET /api/dashboard`: thiếu/thừa trường hoặc sai kiểu đều bị từ chối. */
export function parseDashboard(value: unknown): Dashboard {
  const raw = object(value, ["iocs", "cves"]);
  return {
    iocs: raw.iocs === null ? null : parseIocs(raw.iocs),
    cves: raw.cves === null ? null : parseCves(raw.cves),
  };
}

export function createSampleDashboardProvider(): DashboardProvider {
  return { load: async () => parseDashboard(sample.response) };
}

type Fetcher = (input: RequestInfo | URL, init?: RequestInit) => Promise<Response>;

export function createDashboardHttpProvider({
  fetcher = globalThis.fetch.bind(globalThis),
}: { fetcher?: Fetcher } = {}): DashboardProvider {
  return {
    async load() {
      const controller = new AbortController();
      const timeout = setTimeout(() => controller.abort(), 10_000);
      try {
        const response = await fetcher("/api/dashboard", {
          method: "GET",
          credentials: "same-origin",
          cache: "no-store",
          redirect: "error",
          headers: { Accept: "application/json" },
          signal: controller.signal,
        });
        const body = await readApiJson(response, controller.signal);
        if (response.status === 200) return parseDashboard(body);
        const { code } = parseApiError(body);
        if (response.status === 401 && code === "authentication_required") throw new DashboardError("authentication-required");
        if (response.status === 403 && code === "forbidden") throw new DashboardError("forbidden");
        throw new DashboardError("unavailable");
      } catch (error) {
        throw error instanceof DashboardError ? error : new DashboardError("unavailable");
      } finally {
        clearTimeout(timeout);
      }
    },
  };
}
