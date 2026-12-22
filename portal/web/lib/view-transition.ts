import { flushSync } from "react-dom";

/** Đổi giao diện kèm View Transition để phần tử rời màn hình có hiệu ứng; trình duyệt không hỗ trợ thì đổi ngay. */
export function withViewTransition(update: () => void) {
  if (typeof document.startViewTransition !== "function" || matchMedia("(prefers-reduced-motion: reduce)").matches) {
    update();
    return;
  }
  document.startViewTransition(() => flushSync(update));
}
