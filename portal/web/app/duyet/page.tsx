import { DraftReviewApp } from "@/components/draft-review-app";

export const metadata = { title: "Hàng chờ duyệt" };

export default function ReviewPage() {
  return <DraftReviewApp mode="api" />;
}
