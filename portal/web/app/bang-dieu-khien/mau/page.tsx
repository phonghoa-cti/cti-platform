import { DashboardClient } from "@/components/dashboard-app";

export const metadata = { title: "Bảng điều khiển (mẫu)" };

export default function SampleDashboardPage() {
  return <DashboardClient mode="sample" />;
}
