"use client";

import { AdminMarketingPanel } from "@/features/admin/components/admin-marketing-panel";
import { MorningCallEpisodesAdminCard } from "@/features/admin/components/morning-call-episodes-admin-card";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";

export default function AdminMarketingPage() {
  const { locale } = useI18n();
  return (
    <div className="space-y-6">
      <div>
        <p className="text-xs font-bold uppercase tracking-[0.18em] text-teal-700">
          {tri(locale, "Administração · Comunicação & CRM", "Admin · Communications & CRM", "Admin · Communication & CRM")}
        </p>
        <h1 className="mt-1 text-2xl font-bold text-zinc-900">
          {tri(locale, "Marketing e Relações Institucionais", "Marketing & Institutional Relations", "Marketing & Relations Institutionnelles")}
        </h1>
        <p className="mt-1 max-w-3xl text-sm text-zinc-500">
          {tri(
            locale,
            "Gestão de contactos, envio de campanhas por e-mail, métricas globais de desempenho da plataforma e pipeline do Viabiliza+Africa Summit 2028.",
            "Manage institutional contacts, dispatch email campaigns, monitor platform KPIs, and track Viabiliza+Africa Summit 2028 pipeline.",
            "Gérez les contacts, envoyez des campagnes e-mail, suivez les métriques globales et le pipeline Viabiliza+Africa Summit 2028.",
          )}
        </p>
      </div>
      <MorningCallEpisodesAdminCard />
      <AdminMarketingPanel />
    </div>
  );
}
