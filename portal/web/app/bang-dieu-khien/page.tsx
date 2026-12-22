import { DashboardClient } from "@/components/dashboard-app";

export const metadata = { title: "Bảng điều khiển" };

export default function DashboardPage() {
  return <DashboardClient mode="api" />;
}
