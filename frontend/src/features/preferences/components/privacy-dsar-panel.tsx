"use client";

import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { Download, ShieldCheck, Trash2 } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import {
  institutionalFrontsApi,
  type MyPrivacyOverviewResponse,
} from "@/lib/api/institutional-fronts-api";
import { ApiError } from "@/lib/api/http-client";

const CONSENT_ITEMS = [
  { id: "privacy", labelPt: "Política de Privacidade & Protecção de Dados (30 Países)" },
  { id: "statistical_k5", labelPt: "Inclusão anónima em estatísticas macroeconómicas (supressão k ≥ 5)" },
  { id: "erp_sync", labelPt: "Sincronização autorizada com ERP / Contabiliza+" },
  { id: "marketing", labelPt: "Comunicações institucionais, Morning Call e eventos Summit 2028" },
] as const;

export function PrivacyDsarPanel() {
  const { locale } = useI18n();
  const t3 = useCallback((pt: string, en: string, fr: string) => tri(locale, pt, en, fr), [locale]);

  const [country, setCountry] = useState("AO");
  const [data, setData] = useState<MyPrivacyOverviewResponse | null>(null);
  const [exporting, setExporting] = useState(false);
  const [requestingDelete, setRequestingDelete] = useState(false);

  const load = useCallback(async (cc: string) => {
    try {
      const res = await institutionalFrontsApi.getMyPrivacyOverview(cc);
      setData(res);
    } catch {
      // ignore initial error
    }
  }, []);

  useEffect(() => {
    void load(country);
  }, [country, load]);

  async function handleToggleConsent(consentType: string, granted: boolean) {
    try {
      await institutionalFrontsApi.updateConsent({ consent_type: consentType, granted, country_code: country });
      toast.success(t3("Preferência de consentimento registada com selo de auditoria.", "Consent updated.", "Consentement mis à jour."));
      await load(country);
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Erro ao actualizar consentimento.");
    }
  }

  async function handleExport() {
    setExporting(true);
    try {
      await institutionalFrontsApi.downloadMyDsarExport();
      toast.success(t3("Pacote JSON dos seus dados pessoais descarregado (DSAR Portabilidade).", "Personal data JSON exported.", "Export DSAR téléchargé."));
      await load(country);
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Erro ao exportar dados.");
    } finally {
      setExporting(false);
    }
  }

  async function handleErasureRequest() {
    const confirmed = window.confirm(
      t3(
        "Deseja registar um pedido formal de eliminação/anonimização dos seus dados pessoais (Direito ao Esquecimento)?",
        "Submit a formal erasure/anonymization request for your personal data?",
        "Soumettre une demande d'effacement de vos données personnelles ?",
      ),
    );
    if (!confirmed) return;
    setRequestingDelete(true);
    try {
      const res = await institutionalFrontsApi.requestAccountErasure({ country_code: country });
      toast.success(res.message);
      await load(country);
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Erro ao registar pedido.");
    } finally {
      setRequestingDelete(false);
    }
  }

  const consentMap = new Map((data?.consents ?? []).map((c) => [c.consent_type, c.granted]));

  return (
    <Card className="mx-auto mt-6 max-w-4xl space-y-5 p-6">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <p className="flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider text-emerald-700">
            <ShieldCheck className="h-4 w-4" />
            {t3("Privacidade, Consentimentos & Direitos DSAR (30 Países)", "Privacy, Consents & DSAR Rights (30 Countries)", "Confidentialité & Droits DSAR")}
          </p>
          <h2 className="mt-0.5 text-lg font-bold text-zinc-900">
            {t3("Gestão dos Seus Dados Pessoais", "Manage Your Personal Data", "Gérer Vos Données Personnelles")}
          </h2>
          {data?.country_law ? (
            <p className="mt-1 text-xs text-zinc-600">
              <strong>Enquadramento ({data.country_law.country}):</strong> {data.country_law.law} ·{" "}
              {data.country_law.authority} (SLA DSAR: {data.country_law.dsar_days} dias)
            </p>
          ) : null}
        </div>
        <select
          value={country}
          onChange={(e) => setCountry(e.target.value)}
          className="rounded-lg border border-zinc-300 bg-white px-3 py-1.5 text-xs font-semibold"
        >
          <option value="AO">Angola (Lei 22/11 · APD)</option>
          <option value="ZA">África do Sul (POPIA)</option>
          <option value="MZ">Moçambique</option>
          <option value="NA">Namíbia</option>
          <option value="BW">Botswana</option>
          <option value="NG">Nigéria (NDPA 2023)</option>
          <option value="KE">Quénia (DPA 2019)</option>
          <option value="GH">Gana (Act 843)</option>
          <option value="MA">Marrocos (Loi 09-08)</option>
          <option value="CV">Cabo Verde (CNPD)</option>
        </select>
      </div>

      <div className="space-y-2">
        {CONSENT_ITEMS.map((item) => {
          const checked = Boolean(consentMap.get(item.id));
          return (
            <label
              key={item.id}
              className="flex cursor-pointer items-center justify-between gap-3 rounded-xl border border-zinc-200 bg-zinc-50/60 px-4 py-3 text-xs"
            >
              <span className="font-medium text-zinc-800">{item.labelPt}</span>
              <input
                type="checkbox"
                checked={checked}
                onChange={(e) => void handleToggleConsent(item.id, e.target.checked)}
                className="h-4 w-4 accent-emerald-700"
              />
            </label>
          );
        })}
      </div>

      <div className="flex flex-wrap items-center justify-between gap-3 border-t border-zinc-200 pt-4">
        <div className="flex flex-wrap gap-2">
          <Button size="sm" variant="outline" loading={exporting} onClick={() => void handleExport()}>
            <Download className="mr-1.5 h-3.5 w-3.5 text-emerald-700" />
            {t3("Exportar os Meus Dados (JSON)", "Export My Data (JSON)", "Exporter Mes Données")}
          </Button>
          <Button size="sm" variant="outline" loading={requestingDelete} onClick={() => void handleErasureRequest()}>
            <Trash2 className="mr-1.5 h-3.5 w-3.5 text-rose-600" />
            {t3("Solicitar Eliminação / Esquecimento", "Request Account Erasure", "Demander Effacement")}
          </Button>
        </div>
        <span className="text-[11px] text-zinc-500">
          DPO: <a href="mailto:privacidade@viabiliza.africa" className="text-emerald-700 hover:underline">privacidade@viabiliza.africa</a>
        </span>
      </div>
    </Card>
  );
}
