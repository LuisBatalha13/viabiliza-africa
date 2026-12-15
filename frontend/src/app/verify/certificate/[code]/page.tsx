import { VerifyCertificateClient } from "./verify-certificate-client";

export default async function VerifyCertificatePage({
  params,
}: {
  params: Promise<{ code: string }>;
}) {
  const { code } = await params;
  return <VerifyCertificateClient code={code} />;
}
