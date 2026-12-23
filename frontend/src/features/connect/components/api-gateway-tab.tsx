"use client";

import { Copy, KeyRound, Trash2 } from "lucide-react";
import { toast } from "sonner";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import type { ConnectApiKeyItem } from "@/lib/types/connect";

export function ApiGatewayTab({
  apiKeys,
  newKeyName,
  onNewKeyNameChange,
  plainKeyOnce,
  creatingKey,
  onCreateApiKey,
  onRevokeKey,
}: {
  apiKeys: ConnectApiKeyItem[];
  newKeyName: string;
  onNewKeyNameChange: (value: string) => void;
  plainKeyOnce: string | null;
  creatingKey: boolean;
  onCreateApiKey: () => void;
  onRevokeKey: (keyId: string) => void;
}) {
  const { locale } = useI18n();

  return (
    <div className="grid gap-4 lg:grid-cols-12">
      <Card variant="panel" className="space-y-3 lg:col-span-6">
        <CardHeader
          eyebrow="B2B & Banking API Gateway"
          title={tri(
            locale,
            "Chaves de API (`X-Viabiliza-Api-Key`) & Metering",
            "API Keys (`X-Viabiliza-Api-Key`) & Metering",
            "Clés API (`X-Viabiliza-Api-Key`) & Metering",
          )}
          description={tri(
            locale,
            "Integre ERPs, sistemas bancários e dashboards BI directamente no Gateway ViabilizA+.",
            "Integrate ERPs, banking cores, and BI dashboards directly into the ViabilizA+ Gateway.",
            "Intégrez vos ERP, systèmes bancaires et tableaux BI directement dans la passerelle ViabilizA+.",
          )}
        />
        <div className="flex gap-2">
          <Input
            label=""
            placeholder={tri(
              locale,
              "Nome da integração (ex.: Core Bancário BAI / ERP Primavera)",
              "Integration name (e.g. Core Banking / Primavera ERP)",
              "Nom de l'intégration (ex. : Core Bancaire / ERP Primavera)",
            )}
            value={newKeyName}
            onChange={(e) => onNewKeyNameChange(e.target.value)}
          />
          <Button size="sm" loading={creatingKey} onClick={onCreateApiKey} className="mt-1 shrink-0">
            <KeyRound className="h-3.5 w-3.5" /> {tri(locale, "Gerar Chave", "Generate Key", "Générer Clé")}
          </Button>
        </div>
        {plainKeyOnce ? (
          <div className="rounded-xl border border-amber-300 bg-amber-50 p-3 text-xs">
            <p className="font-bold text-amber-950">
              {tri(
                locale,
                "Copie esta chave agora (exibida apenas uma vez):",
                "Copy this key now (shown only once):",
                "Copiez cette clé maintenant (affichée une seule fois) :",
              )}
            </p>
            <div className="mt-1 flex items-center justify-between gap-2 rounded bg-white px-2.5 py-1.5 font-mono text-[11px]">
              <span className="truncate">{plainKeyOnce}</span>
              <button
                type="button"
                onClick={() => {
                  void navigator.clipboard.writeText(plainKeyOnce);
                  toast.success(tri(locale, "Chave copiada", "Key copied", "Clé copiée"));
                }}
                className="text-[#0B2265] hover:underline"
              >
                <Copy className="h-3.5 w-3.5" />
              </button>
            </div>
          </div>
        ) : null}

        <div className="space-y-2 text-xs">
          {apiKeys.map((k) => (
            <div key={k.id} className="flex items-center justify-between rounded-lg border border-slate-200 p-2.5">
              <div>
                <div className="flex items-center gap-2">
                  <span className="font-semibold text-slate-900">{k.key_name}</span>
                  <Badge variant={k.is_active ? "success" : "danger"}>
                    {k.is_active ? tri(locale, "Activa", "Active", "Active") : tri(locale, "Revogada", "Revoked", "Révoquée")}
                  </Badge>
                </div>
                <p className="mt-0.5 font-mono text-[11px] tabular-nums text-slate-500">
                  {k.key_prefix}... · {k.requests_count} {tri(locale, "chamadas", "requests", "requêtes")}
                </p>
              </div>
              {k.is_active ? (
                <Button size="sm" variant="outline" onClick={() => onRevokeKey(k.id)}>
                  <Trash2 className="h-3.5 w-3.5 text-rose-600" />
                </Button>
              ) : null}
            </div>
          ))}
        </div>
      </Card>

      <Card variant="panel" className="lg:col-span-6">
        <CardHeader
          eyebrow={tri(locale, "Documentação Rápida (cURL)", "Quick Docs (cURL)", "Documentation Rapide (cURL)")}
          title={tri(locale, "Endpoints Públicos Autenticados", "Authenticated Public Endpoints", "Points d'Accès Publics Authentifiés")}
          description={tri(
            locale,
            "Pronto para consumir Cost DB, Orçamentador e Financials Canónicos",
            "Ready to query Cost DB, Costing Engine, and Canonical Financials",
            "Prêt pour interroger Cost DB, Chiffrage et États Canoniques",
          )}
        />
        <pre className="overflow-x-auto rounded-xl bg-slate-950 p-4 text-[11px] leading-relaxed text-slate-200">
{`# 1. ${tri(locale, "Consultar Preços Regionais (Africa Cost DB)", "Query Regional Prices (Africa Cost DB)", "Consulter les Prix Régionaux (Africa Cost DB)")}
curl -H "X-Viabiliza-Api-Key: YOUR_API_KEY" \\
  "https://api.viabiliza-africa.com/api/v1/prices?country=AO&product=cimento_50kg&province=Luanda"

# 2. ${tri(locale, "Consultar Histórico de Preços (6 Meses)", "Query Price History (6 Months)", "Consulter l'Historique des Prix (6 Mois)")}
curl -H "X-Viabiliza-Api-Key: YOUR_API_KEY" \\
  "https://api.viabiliza-africa.com/api/v1/prices/history?product=cimento_50kg&country=AO"

# 3. ${tri(locale, "Orçamentação Paramétrica de Projecto", "Parametric Project Costing", "Chiffrage Paramétrique de Projet")}
curl -X POST -H "X-Viabiliza-Api-Key: YOUR_API_KEY" \\
  -H "Content-Type: application/json" \\
  -d '{"projectType":"factory","country":"AO","location":"Huambo","area":5000,"employees":120}' \\
  "https://api.viabiliza-africa.com/api/v1/project/costing"

# 4. ${tri(locale, "Financials Canónicos Normalizados (ERP Connect)", "Normalized Canonical Financials (ERP Connect)", "États Financiers Canoniques (ERP Connect)")}
curl -H "X-Viabiliza-Api-Key: YOUR_API_KEY" \\
  "https://api.viabiliza-africa.com/api/v1/connect/company/financials"

# 5. ${tri(locale, "V-MICO: Ingestão de Linhas de Fatura ERP (Mapeamento + Z-Score/IQR)", "V-MICO: ERP Invoice Ingestion (Mapping + Z-Score/IQR)", "V-MICO : Ingestion de Factures ERP (Mapping + Z-Score/IQR)")}
curl -X POST -H "X-Viabiliza-Api-Key: YOUR_API_KEY" \\
  -H "Content-Type: application/json" \\
  -d '{"invoice_number":"FA-101","country":"AO","province":"Luanda","currency":"AOA","items":[{"description":"Cimento CEM II","quantity":100,"unit_price":6200}]}' \\
  "https://api.viabiliza-africa.com/api/v1/erp/import"

# 6. ${tri(locale, "V-MICO: Benchmark Cruzado (ERP vs Numbeo vs World Bank ICP)", "V-MICO: Cross Benchmark (ERP vs Numbeo vs World Bank ICP)", "V-MICO : Benchmark Croisé (ERP vs Numbeo vs PCI Banque Mondiale)")}
curl -H "X-Viabiliza-Api-Key: YOUR_API_KEY" \\
  "https://api.viabiliza-africa.com/api/v1/prices/benchmark?item=cement&country=AO&city=Luanda"`}
        </pre>
      </Card>
    </div>
  );
}
