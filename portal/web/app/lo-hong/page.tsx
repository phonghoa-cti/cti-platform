import { CveHttpClient } from "@/components/cve-http-client";

export const metadata = { title: "Lỗ hổng" };

export default function CvesPage() {
  return <CveHttpClient />;
}
