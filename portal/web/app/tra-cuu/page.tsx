import { IocLookupHttpClient } from "@/components/ioc-lookup-http-client";

export const metadata = { title: "Điều tra IOC" };

export default function IocLookupPage() {
  return <IocLookupHttpClient />;
}
