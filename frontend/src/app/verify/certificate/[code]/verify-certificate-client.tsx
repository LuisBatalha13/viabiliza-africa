"use client";

import { useEffect, useState } from "react";
import { Award, CheckCircle2, ShieldAlert, ShieldCheck } from "lucide-react";

import { LocaleSelector } from "@/components/layout/locale-selector";
import { PageLoader } from "@/components/ui/spinner";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import { ecosystemApi, type ProfessionalCertification } from "@/lib/api/ecosystem-api";
import { formatDateTime } from "@/lib/utils/format";

export function VerifyCertificateClient({ code }: { code: string }) {
  const { locale, intlLocale } = useI18n();
  const t3 = (pt: string, en: string, fr: string) => tri(locale, pt, en, fr);

  const [cert, setCert] = useState<ProfessionalCertification | null>(null);
  const [valid, setValid] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    void ecosystemApi
      .verifyPublicCertificate(code)
      .then((res) => {
        setValid(Boolean(res.valid));
        setCert(res.certificate ?? null);
      })
      .catch((err: Error) => setError(err.message))
      .finally(() => setLoading(false));
  }, [code]);

  const progTitle = cert?.program_meta
    ? tri(
        locale,
        cert.program_meta.title_pt || cert.program_code,
        cert.program_meta.title_en || cert.program_code,
        cert.program_meta.title_fr || cert.program_code,
      )
    : cert?.program_code ?? "";

  return (
    <div className="min-h-screen bg-gradient-to-b from-teal-50/70 to-white">
      <div className="mx-auto max-w-2xl px-4 py-10">
        <div className="mb-4 flex justify-end">
          <LocaleSelector />
        </div>

        <header className="mb-8 text-center">
          <p className="text-xs font-bold uppercase tracking-[0.2em] text-teal-700">
            ViabilizA+ África · Ordens &amp; Universidades
          </p>
          <h1 className="mt-2 text-2xl font-bold text-zinc-900 sm:text-3xl">
            {t3(
              "Verificação de Certificação Profissional",
              "Professional Certification Verification",
              "Vérification de Certification Professionnelle",
            )}
          </h1>
        </header>

        {loading ? (
          <PageLoader message={t3("A verificar certificado...", "Verifying certificate...", "Vérification en cours...")} layout="section" />
        ) : error || !cert || !valid ? (
          <div className="rounded-2xl border border-red-200 bg-red-50 p-8 text-center">
            <ShieldAlert className="mx-auto h-10 w-10 text-red-600" />
            <p className="mt-3 font-semibold text-red-900">
              {t3("Certificado inválido ou revogado", "Certificate invalid or revoked", "Certificat invalide ou révoqué")}
            </p>
            <p className="mt-1 text-sm text-red-700">{error || cert?.certificate_code}</p>
          </div>
        ) : (
          <div className="rounded-2xl border border-emerald-200 bg-emerald-50/80 p-6 space-y-4">
            <div className="flex items-start gap-4">
              <ShieldCheck className="h-10 w-10 shrink-0 text-emerald-600" />
              <div className="space-y-1.5">
                <p className="text-lg font-bold text-zinc-900">{cert.holder_name}</p>
                <p className="inline-flex items-center gap-1.5 text-sm font-semibold text-teal-900">
                  <Award className="h-4 w-4 text-amber-600" />
                  {progTitle}
                </p>
                <div className="flex flex-wrap gap-2 pt-1 text-xs">
                  <span className="rounded-full bg-white px-3 py-1 font-mono font-bold text-zinc-800">
                    {cert.certificate_code}
                  </span>
                  {cert.order_license ? (
                    <span className="rounded-full bg-white px-3 py-1 font-medium text-zinc-700">
                      {cert.order_license}
                    </span>
                  ) : null}
                  <span className="rounded-full bg-white px-3 py-1 font-semibold text-emerald-800">
                    {t3("Avaliação Prática:", "Practical Score:", "Note Pratique :")} {Number(cert.final_score).toFixed(1)}%
                  </span>
                </div>
                <p className="pt-2 font-mono text-[11px] text-zinc-500 break-all">
                  SHA-256: {cert.verification_hash}
                </p>
                <p className="flex items-center gap-1 text-xs text-emerald-800">
                  <CheckCircle2 className="h-4 w-4" />
                  {t3("Emitido em", "Issued on", "Émis le")} {formatDateTime(cert.issued_at, intlLocale)}
                </p>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
