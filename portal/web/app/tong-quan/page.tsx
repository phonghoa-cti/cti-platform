import { OverviewClient } from "@/components/overview-app";

export const metadata = { title: "Tổng quan" };

export default function OverviewPage() {
  return <OverviewClient mode="api" />;
}
