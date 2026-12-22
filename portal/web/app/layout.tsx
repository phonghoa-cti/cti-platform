import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: { default: "Phong Hỏa", template: "%s · Phong Hỏa" },
  description: "Phong Hỏa — nền tảng Threat Intelligence cho doanh nghiệp vừa và nhỏ",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="vi">
      <body>{children}</body>
    </html>
  );
}
