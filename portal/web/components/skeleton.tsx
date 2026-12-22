/** Khung chờ khi tải; chữ báo trạng thái vẫn do `role="status"` của từng màn đọc cho trình đọc màn hình. */
export function Skeleton({ rows = 5, kpis = false }: { rows?: number; kpis?: boolean }) {
  return <div className="skeleton" aria-hidden="true">
    {kpis && <div className="skeleton__kpis">{[0, 1, 2, 3].map((index) => <span key={index} />)}</div>}
    <div className="skeleton__rows">{Array.from({ length: rows }, (_, index) => <span key={index} />)}</div>
  </div>;
}
