"use client";

import type { RefObject } from "react";
import { Landmark, Send, Upload } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import type {
  CanonicalBankingPayload,
  CanonicalErpPayload,
  ConnectCompanyFinancialsResponse,
} from "@/lib/types/connect";
import { safeLocale } from "@/lib/utils/number-format";

export function ErpStandardizerTab({
  erpSystem,
  onErpSystemChange,
  erpCompany,
  onErpCompanyChange,
  erpPeriod,
  onErpPeriodChange,
  erpCurrency,
  onErpCurrencyChange,
  uploadingErp,
  erpFileRef,
  onErpUpload,
  onQuickDemoErp,
  bankCode,
  onBankCodeChange,
  bankAccount,
  onBankAccountChange,
  uploadingBank,
  bankFileRef,
  onBankUpload,
  latestErp,
  latestBank,
  connectData,
  onOpenApplyIpo,
}: {
  erpSystem: string;
  onErpSystemChange: (v: string) => void;
  erpCompany: string;
  onErpCompanyChange: (v: string) => void;
  erpPeriod: string;
  onErpPeriodChange: (v: string) => void;
  erpCurrency: string;
  onErpCurrencyChange: (v: string) => void;
  uploadingErp: boolean;
  erpFileRef: RefObject<HTMLInputElement | null>;
  onErpUpload: (file?: File) => void;
  onQuickDemoErp: () => void;
  bankCode: string;
  onBankCodeChange: (v: string) => void;
  bankAccount: string;
  onBankAccountChange: (v: string) => void;
  uploadingBank: boolean;
  bankFileRef: RefObject<HTMLInputElement | null>;
  onBankUpload: (file?: File) => void;
  latestErp?: CanonicalErpPayload | null;
  latestBank?: CanonicalBankingPayload | null;
  connectData: ConnectCompanyFinancialsResponse | null;
  onOpenApplyIpo: (feedId?: string) => void;
}) {
  const { locale, intlLocale } = useI18n();

  return (
    <div className="space-y-4">
      <div className="grid gap-4 lg:grid-cols-2">
        {/* ERP Connector Card */}
        <Card variant="panel" className="space-y-3">
          <CardHeader
            eyebrow="ERP Connector Service"
            title={tri(
              locale,
              "Normalizador Multi-ERP & SAF-T AO (XML / Excel / CSV)",
              "Multi-ERP & SAF-T AO Normalizer (XML / Excel / CSV)",
              "Normaliseur Multi-ERP & SAF-T AO (XML / Excel / CSV)",
            )}
            description="SAP · Primavera · Sage · Dynamics · Odoo · QuickBooks · Oracle · SAF-T AO"
          />
          <div className="grid gap-2.5 sm:grid-cols-2">
            <div className="flex flex-col gap-1 text-xs">
              <label className="font-semibold text-slate-700">
                {tri(locale, "Sistema ERP de Origem", "Source ERP System", "Système ERP Source")}
              </label>
              <select
                value={erpSystem}
                onChange={(e) => onErpSystemChange(e.target.value)}
                className="h-9 rounded-lg border border-slate-300 bg-white px-2.5 text-xs"
              >
                <option value="primavera">Primavera ERP (Cegid)</option>
                <option value="sap">SAP S/4HANA / Business One</option>
                <option value="sage">Sage / PGC Angola</option>
                <option value="saft_ao">SAF-T AO (XML AGT)</option>
                <option value="odoo">Odoo</option>
                <option value="dynamics">Microsoft Dynamics 365</option>
                <option value="quickbooks">QuickBooks</option>
                <option value="oracle">Oracle NetSuite</option>
              </select>
            </div>
            <Input
              label={tri(locale, "Empresa", "Company", "Entreprise")}
              value={erpCompany}
              onChange={(e) => onErpCompanyChange(e.target.value)}
            />
            <Input
              label={tri(locale, "Período (Ano / AAAA-MM)", "Period (Year / YYYY-MM)", "Période (Année / AAAA-MM)")}
              value={erpPeriod}
              onChange={(e) => onErpPeriodChange(e.target.value)}
            />
            <Input
              label={tri(locale, "Moeda", "Currency", "Devise")}
              value={erpCurrency}
              onChange={(e) => onErpCurrencyChange(e.target.value)}
            />
          </div>
          <input
            ref={erpFileRef}
            type="file"
            accept=".xml,.csv,.xlsx,.xlsm,.json"
            className="hidden"
            onChange={(e) => onErpUpload(e.target.files?.[0])}
          />
          <div className="flex flex-wrap gap-2 pt-1">
            <Button size="sm" loading={uploadingErp} onClick={() => erpFileRef.current?.click()}>
              <Upload className="h-3.5 w-3.5" />{" "}
              {tri(locale, "Importar Balancete / SAF-T AO", "Import Trial Balance / SAF-T AO", "Importer Balance / SAF-T AO")}
            </Button>
            <Button size="sm" variant="outline" loading={uploadingErp} onClick={onQuickDemoErp}>
              {tri(
                locale,
                `Testar Payload Normalizado (${erpSystem.toUpperCase()})`,
                `Test Normalized Payload (${erpSystem.toUpperCase()})`,
                `Tester Charge Normalisée (${erpSystem.toUpperCase()})`,
              )}
            </Button>
          </div>
        </Card>

        {/* Banking Connector Card */}
        <Card variant="panel" className="space-y-3">
          <CardHeader
            eyebrow="Banking Connector Service"
            title={tri(
              locale,
              "Normalizador de Extractos & Open Banking",
              "Bank Statement & Open Banking Normalizer",
              "Normaliseur de Relevés & Open Banking",
            )}
            description="BAI · BFA · Standard Bank · Access Bank · Millennium Atlântico"
          />
          <div className="grid gap-2.5 sm:grid-cols-2">
            <div className="flex flex-col gap-1 text-xs">
              <label className="font-semibold text-slate-700">
                {tri(locale, "Banco / Provedor", "Bank / Provider", "Banque / Fournisseur")}
              </label>
              <select
                value={bankCode}
                onChange={(e) => onBankCodeChange(e.target.value)}
                className="h-9 rounded-lg border border-slate-300 bg-white px-2.5 text-xs"
              >
                <option value="bai">BAI — Banco Angolano de Investimentos</option>
                <option value="bfa">BFA — Banco de Fomento Angola</option>
                <option value="standard_bank">Standard Bank Africa</option>
                <option value="access_bank">Access Bank</option>
                <option value="millennium_atlantico">Banco Millennium Atlântico</option>
                <option value="open_banking">Open Banking API Feed</option>
              </select>
            </div>
            <Input
              label={tri(locale, "IBAN / Conta", "IBAN / Account", "IBAN / Compte")}
              value={bankAccount}
              onChange={(e) => onBankAccountChange(e.target.value)}
            />
          </div>
          <input
            ref={bankFileRef}
            type="file"
            accept=".csv,.xlsx,.xlsm"
            className="hidden"
            onChange={(e) => onBankUpload(e.target.files?.[0])}
          />
          <div className="flex flex-wrap items-center justify-between gap-2 pt-2">
            <Button size="sm" loading={uploadingBank} onClick={() => bankFileRef.current?.click()}>
              <Landmark className="h-3.5 w-3.5" />{" "}
              {tri(locale, "Normalizar Extracto (.csv / .xlsx)", "Normalize Statement (.csv / .xlsx)", "Normaliser Relevé (.csv / .xlsx)")}
            </Button>
            {latestBank ? (
              <div className="text-xs tabular-nums text-slate-700">
                {tri(locale, "Saldo Canónico:", "Canonical Balance:", "Solde Canonique :")}{" "}
                <strong>
                  {safeLocale(latestBank.balance, intlLocale)} {latestBank.currency}
                </strong>
              </div>
            ) : null}
          </div>
        </Card>
      </div>

      {/* Canonical Output Preview */}
      <div className="grid gap-4 lg:grid-cols-12">
        <Card variant="panel" className="lg:col-span-6">
          <div className="mb-2 flex items-center justify-between">
            <CardHeader
              title={tri(
                locale,
                "Último Output Canónico ERP (`GET /api/v1/connect/company/financials`)",
                "Latest Canonical ERP Output (`GET /api/v1/connect/company/financials`)",
                "Dernière Sortie Canonique ERP (`GET /api/v1/connect/company/financials`)",
              )}
            />
            {latestErp ? (
              <Button size="sm" className="bg-amber-600 text-slate-950 hover:bg-amber-300" onClick={() => onOpenApplyIpo()}>
                <Send className="h-3.5 w-3.5" /> {tri(locale, "Injectar no /ipo", "Inject into /ipo", "Injecter dans /ipo")}
              </Button>
            ) : null}
          </div>
          {latestErp ? (
            <pre className="max-h-72 overflow-auto rounded-xl bg-slate-950 p-3.5 text-[11px] text-emerald-300">
              {JSON.stringify(latestErp, null, 2)}
            </pre>
          ) : (
            <p className="py-8 text-center text-xs text-slate-500">
              {tri(
                locale,
                'Carregue um balancete ERP/SAF-T ou clique em "Testar Payload Normalizado" para ver o formato canónico.',
                'Upload an ERP/SAF-T file or click "Test Normalized Payload" to preview the canonical schema.',
                'Importez un fichier ERP/SAF-T ou cliquez sur « Tester Charge Normalisée » pour voir le schéma canonique.',
              )}
            </p>
          )}
        </Card>

        <Card variant="panel" className="lg:col-span-6">
          <CardHeader
            title={`${tri(locale, "Histórico de Feeds Normalizados", "Normalized Feeds History", "Historique des Flux Normalisés")} (${connectData?.feeds.length ?? 0})`}
          />
          <div className="max-h-72 space-y-2 overflow-y-auto text-xs">
            {(connectData?.feeds ?? []).map((f) => (
              <div key={f.id} className="flex items-center justify-between rounded-lg border border-slate-200 p-2.5">
                <div>
                  <div className="flex items-center gap-2">
                    <Badge variant={f.feed_kind === "erp" ? "info" : "success"}>{f.source_system.toUpperCase()}</Badge>
                    <span className="font-semibold text-slate-900">{f.company_name}</span>
                  </div>
                  <p className="mt-0.5 text-[11px] text-slate-500">
                    {tri(locale, "Período", "Period", "Période")} {f.period_label} · {tri(locale, "Moeda", "Currency", "Devise")} {f.currency}
                  </p>
                </div>
                {f.feed_kind === "erp" ? (
                  <Button size="sm" variant="outline" onClick={() => onOpenApplyIpo(f.id)}>
                    {tri(locale, "Enviar p/ IPO", "Send to IPO", "Envoyer vers IPO")}
                  </Button>
                ) : null}
              </div>
            ))}
          </div>
        </Card>
      </div>
    </div>
  );
}
