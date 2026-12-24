"use client";

import { useState } from "react";
import { toast } from "sonner";
import { FileSpreadsheet, ShieldAlert, Upload } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { tri } from "@/i18n/tri";
import { localizeIneCategory } from "@/lib/i18n/project-labels";
import { ApiError } from "@/lib/api/http-client";
import { importsApi } from "@/lib/api/imports-api";
import type { ImportDashboardResponse, ImportStatisticRecord } from "@/lib/types/imports";
import { fmtCompactMoney } from "@/features/imports/components/imports-dashboard-helpers";

interface ImportsDataTabProps {
  locale: string;
  intlLocale: string;
  dashboard: ImportDashboardResponse | null;
  statistics: ImportStatisticRecord[];
  catName: (c: { category_code?: string; code?: string; name_pt: string; name_en?: string }) => string;
  onRefresh: () => Promise<void>;
  onDownloadBlob: (fn: () => Promise<{ blob: Blob; filename: string }>, fallbackName: string) => Promise<void>;
}

export function ImportsDataTab({
  locale,
  intlLocale,
  dashboard,
  statistics,
  catName,
  onRefresh,
  onDownloadBlob,
}: ImportsDataTabProps) {
  const [statCat, setStatCat] = useState("alimentares");
  const [statHs, setStatHs] = useState("");
  const [statPeriod, setStatPeriod] = useState("2026-11");
  const [statPeriodDate, setStatPeriodDate] = useState("2026-11-01");
  const [statAoa, setStatAoa] = useState("");
  const [statUsd, setStatUsd] = useState("");
  const [statStruct, setStatStruct] = useState("");
  const [statYoy, setStatYoy] = useState("");
  const [statSource, setStatSource] = useState<"INE" | "AGT">("INE");
  const [statDoc, setStatDoc] = useState("");
  const [statStatus, setStatStatus] = useState<"preliminary" | "definitive">("preliminary");
  const [savingStat, setSavingStat] = useState(false);

  const [uploadFile, setUploadFile] = useState<File | null>(null);
  const [uploadPreview, setUploadPreview] = useState<Record<string, unknown>[] | null>(null);
  const [uploading, setUploading] = useState(false);

  async function handleSaveStatistic(e: React.FormEvent) {
    e.preventDefault();
    if (!statAoa || !statPeriod) {
      toast.error(
        tri(
          locale,
          "Preencha o período e o valor em AOA.",
          "Fill in the period and AOA value.",
          "Renseignez la période et la valeur en AOA.",
        ),
      );
      return;
    }
    setSavingStat(true);
    try {
      await importsApi.upsertStatistic({
        category_code: statCat,
        hs_code: statHs || null,
        period: statPeriod,
        period_type: "monthly",
        period_date: statPeriodDate,
        import_value_aoa: statAoa,
        import_value_usd: statUsd || null,
        structure_pct: statStruct || "0",
        yoy_growth: statYoy || "0",
        source: statSource,
        source_document:
          statDoc ||
          tri(
            locale,
            `Registo ${statSource} ${statPeriod}`,
            `Record ${statSource} ${statPeriod}`,
            `Enregistrement ${statSource} ${statPeriod}`,
          ),
        data_status: statStatus,
      });
      toast.success(
        tri(
          locale,
          "Estatística INE/AGT gravada e recalculada no radar!",
          "INE/AGT statistic saved and recalculated in radar!",
          "Statistique INE/AGT enregistrée et recalculée dans le radar !",
        ),
      );
      setStatAoa("");
      setStatUsd("");
      await onRefresh();
    } catch (err) {
      toast.error(
        err instanceof ApiError
          ? err.message
          : tri(
              locale,
              "Erro ao gravar série estatística",
              "Error saving statistical series",
              "Erreur lors de l'enregistrement de la série statistique",
            ),
      );
    } finally {
      setSavingStat(false);
    }
  }

  async function handleBulkUpload(dryRun: boolean) {
    if (!uploadFile) {
      toast.error(
        tri(
          locale,
          "Seleccione um ficheiro CSV ou XLSX primeiro.",
          "Select a CSV or XLSX file first.",
          "Sélectionnez d'abord un fichier CSV ou XLSX.",
        ),
      );
      return;
    }
    setUploading(true);
    try {
      const res = await importsApi.uploadStatisticsFile(uploadFile, dryRun);
      if (dryRun) {
        setUploadPreview(res.preview ?? []);
        toast.info(
          tri(
            locale,
            `Pré-visualização pronta: ${res.rows_count ?? 0} linhas válidas.`,
            `Preview ready: ${res.rows_count ?? 0} valid rows.`,
            `Aperçu prêt : ${res.rows_count ?? 0} lignes valides.`,
          ),
        );
      } else {
        setUploadPreview(null);
        setUploadFile(null);
        toast.success(
          tri(
            locale,
            `${res.imported_count ?? 0} registos INE/AGT importados com sucesso!`,
            `${res.imported_count ?? 0} INE/AGT records imported successfully!`,
            `${res.imported_count ?? 0} enregistrements INE/AGT importés avec succès !`,
          ),
        );
        await onRefresh();
      }
    } catch (err) {
      toast.error(
        err instanceof Error
          ? err.message
          : tri(locale, "Erro na importação em lote", "Bulk import error", "Erreur lors de l'importation en lot"),
      );
    } finally {
      setUploading(false);
    }
  }

  return (
    <div className="space-y-6">
      {dashboard?.permissions.can_manage_statistics ? (
        <div className="grid gap-6 lg:grid-cols-2">
          <Card className="p-5 space-y-4">
            <CardHeader
              title={tri(
                locale,
                "Registar / Atualizar Série INE ou AGT",
                "Record / Update INE or AGT Series",
                "Enregistrer / Mettre à jour Série INE ou AGT",
              )}
              description={tri(
                locale,
                "Suporta séries mensais/trimestrais do INE e campo hs_code para granularidade aduaneira AGT.",
                "Supports monthly/quarterly INE series and hs_code field for AGT customs granularity.",
                "Prend en charge les séries mensuelles/trimestrielles INE et le champ hs_code pour la granularité douanière AGT.",
              )}
            />
            <form onSubmit={(e) => void handleSaveStatistic(e)} className="grid gap-3 sm:grid-cols-2">
              <Select
                label={tri(locale, "Categoria INE", "INE Category", "Catégorie INE")}
                value={statCat}
                onChange={(e) => setStatCat(e.target.value)}
              >
                {(dashboard.category_catalog ?? []).map((c) => (
                  <option key={c.code} value={c.code}>
                    {catName(c)}
                  </option>
                ))}
              </Select>
              <Input
                label={tri(locale, "Código SH / HS (AGT v2.0 opcional)", "HS Code (AGT v2.0 optional)", "Code SH / HS (AGT v2.0 optionnel)")}
                placeholder="Ex: 100630"
                value={statHs}
                onChange={(e) => setStatHs(e.target.value)}
              />
              <Input
                label={tri(locale, "Período (YYYY-MM ou YYYY-Q1)", "Period (YYYY-MM or YYYY-Q1)", "Période (YYYY-MM ou YYYY-Q1)")}
                value={statPeriod}
                onChange={(e) => setStatPeriod(e.target.value)}
                required
              />
              <Input
                label={tri(locale, "Data de Referência", "Reference Date", "Date de Référence")}
                type="date"
                value={statPeriodDate}
                onChange={(e) => setStatPeriodDate(e.target.value)}
                required
              />
              <Input
                label={tri(locale, "Valor Importado (AOA)", "Import Value (AOA)", "Valeur Importée (AOA)")}
                type="number"
                placeholder="Ex: 112400000000"
                value={statAoa}
                onChange={(e) => setStatAoa(e.target.value)}
                required
              />
              <Input
                label={tri(locale, "Valor Importado (USD opcional)", "Import Value (USD optional)", "Valeur Importée (USD optionnel)")}
                type="number"
                placeholder="Ex: 122500000"
                value={statUsd}
                onChange={(e) => setStatUsd(e.target.value)}
              />
              <Input
                label={tri(locale, "Estrutura (%) no Total", "Share (%) of Total", "Part (%) dans le Total")}
                type="number"
                step="0.01"
                placeholder="Ex: 8.45"
                value={statStruct}
                onChange={(e) => setStatStruct(e.target.value)}
              />
              <Input
                label={tri(locale, "Crescimento Homólogo (%)", "YoY Growth (%)", "Croissance Annuelle (%)")}
                type="number"
                step="0.01"
                placeholder="Ex: 29.80"
                value={statYoy}
                onChange={(e) => setStatYoy(e.target.value)}
              />
              <Select
                label={tri(locale, "Fonte", "Source", "Source")}
                value={statSource}
                onChange={(e) => setStatSource(e.target.value as "INE" | "AGT")}
              >
                <option value="INE">
                  {tri(
                    locale,
                    "INE — Estatísticas Comércio Externo",
                    "INE — Foreign Trade Statistics",
                    "INE — Statistiques du Commerce Extérieur",
                  )}
                </option>
                <option value="AGT">
                  {tri(locale, "AGT — Pauta Aduaneira", "AGT — Customs Tariff", "AGT — Tarif Douanier")}
                </option>
              </Select>
              <Select
                label={tri(locale, "Estado do Dado", "Data Status", "Statut des Données")}
                value={statStatus}
                onChange={(e) => setStatStatus(e.target.value as "preliminary" | "definitive")}
              >
                <option value="preliminary">{tri(locale, "Preliminar", "Preliminary", "Préliminaire")}</option>
                <option value="definitive">{tri(locale, "Definitivo", "Definitive", "Définitif")}</option>
              </Select>
              <div className="sm:col-span-2">
                <Input
                  label={tri(locale, "Documento de Origem / Boletim", "Source Document / Bulletin", "Document Source / Bulletin")}
                  placeholder={tri(
                    locale,
                    "Ex: Folha de Informação Rápida INE - Nov/2026",
                    "e.g. INE Quick Info Bulletin - Nov/2026",
                    "Ex : Bulletin d'Information Rapide INE - Nov/2026",
                  )}
                  value={statDoc}
                  onChange={(e) => setStatDoc(e.target.value)}
                />
              </div>
              <div className="sm:col-span-2 flex justify-end">
                <Button type="submit" loading={savingStat}>
                  {tri(locale, "Guardar Série no Radar", "Save Series to Radar", "Enregistrer la Série")}
                </Button>
              </div>
            </form>
          </Card>

          <Card className="p-5 space-y-4">
            <CardHeader
              title={tri(
                locale,
                "Importação em Lote (CSV / XLSX do INE ou AGT)",
                "Bulk Import (INE or AGT CSV / XLSX)",
                "Importation en Lot (CSV / XLSX INE ou AGT)",
              )}
              description={tri(
                locale,
                "Importe dezenas de categorias ou códigos SH de uma só vez a partir dos boletins oficiais.",
                "Import dozens of categories or HS codes at once from official bulletins.",
                "Importez des dizaines de catégories ou codes SH en une seule fois depuis les bulletins officiels.",
              )}
            />
            <div className="space-y-3">
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={() =>
                  void onDownloadBlob(
                    () => importsApi.downloadTemplateCsv(),
                    "modelo_ine_agt_importacoes.csv",
                  )
                }
              >
                <FileSpreadsheet className="h-4 w-4" />
                {tri(
                  locale,
                  "Descarregar Modelo CSV (INE / AGT)",
                  "Download CSV Template (INE / AGT)",
                  "Télécharger le Modèle CSV (INE / AGT)",
                )}
              </Button>

              <input
                type="file"
                accept=".csv,.xlsx,.xlsm"
                onChange={(e) => {
                  setUploadFile(e.target.files?.[0] ?? null);
                  setUploadPreview(null);
                }}
                className="block w-full rounded-xl border border-slate-200 p-2.5 text-xs text-slate-700"
              />

              <div className="flex flex-wrap gap-2">
                <Button
                  type="button"
                  variant="outline"
                  disabled={!uploadFile}
                  loading={uploading}
                  onClick={() => void handleBulkUpload(true)}
                >
                  {tri(locale, "Pré-visualizar", "Preview", "Prévisualiser")}
                </Button>
                <Button
                  type="button"
                  disabled={!uploadFile}
                  loading={uploading}
                  onClick={() => void handleBulkUpload(false)}
                >
                  <Upload className="h-4 w-4" />
                  {tri(locale, "Importar & Atualizar Radar", "Import & Refresh Radar", "Importer & Actualiser le Radar")}
                </Button>
              </div>

              {uploadPreview && uploadPreview.length > 0 ? (
                <div className="max-h-48 overflow-auto rounded-lg border border-slate-200 bg-slate-50 p-2 text-xs">
                  <p className="font-semibold text-slate-700 mb-1">
                    {tri(locale, "Pré-visualização", "Preview", "Aperçu")} ({uploadPreview.length}{" "}
                    {tri(locale, "linhas", "rows", "lignes")}):
                  </p>
                  {uploadPreview.slice(0, 6).map((r, i) => (
                    <div key={i} className="truncate py-0.5 text-slate-600">
                      {String(r.period)} · {String(r.category_code)} · {String(r.import_value_aoa)} AOA (YoY {String(r.yoy_growth)}%)
                    </div>
                  ))}
                </div>
              ) : null}
            </div>
          </Card>
        </div>
      ) : (
        <Card className="p-4 bg-slate-50 border-slate-200 text-xs text-slate-600 flex items-center gap-2">
          <ShieldAlert className="h-4 w-4 text-slate-500" />
          {tri(
            locale,
            "Modo de consulta: apenas administradores e analistas financeiros podem publicar novas séries do INE/AGT.",
            "Read-only mode: only administrators and financial analysts can publish new INE/AGT series.",
            "Mode lecture seule : seuls les administrateurs et analystes financiers peuvent publier de nouvelles séries INE/AGT.",
          )}
        </Card>
      )}

      <Card className="overflow-hidden">
        <div className="border-b border-slate-200 px-4 py-3 font-semibold text-sm text-slate-800">
          {tri(
            locale,
            "Registos Históricos Armazenados",
            "Stored Historical Records",
            "Enregistrements Historiques Stockés",
          )}{" "}
          ({statistics.length})
        </div>
        <div className="overflow-x-auto max-h-[420px]">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-slate-500 uppercase border-b border-slate-200">
              <tr>
                <th className="px-4 py-2.5">{tri(locale, "Período", "Period", "Période")}</th>
                <th className="px-4 py-2.5">{tri(locale, "Categoria", "Category", "Catégorie")}</th>
                <th className="px-4 py-2.5">{tri(locale, "Código SH", "HS Code", "Code SH")}</th>
                <th className="px-4 py-2.5">{tri(locale, "Valor AOA", "AOA Value", "Valeur AOA")}</th>
                <th className="px-4 py-2.5">{tri(locale, "Valor USD", "USD Value", "Valeur USD")}</th>
                <th className="px-4 py-2.5">{tri(locale, "Estrutura", "Share", "Structure")}</th>
                <th className="px-4 py-2.5">{tri(locale, "Homólogo", "YoY", "Glissement")}</th>
                <th className="px-4 py-2.5">{tri(locale, "Fonte / Estado", "Source / Status", "Source / Statut")}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {statistics.map((st) => (
                <tr key={st.id} className="hover:bg-slate-50">
                  <td className="px-4 py-2.5 font-semibold">{st.period}</td>
                  <td className="px-4 py-2.5">
                    {st.category_code
                      ? localizeIneCategory(st.category_code, st.product_label, null, locale)
                      : st.product_label || "—"}
                  </td>
                  <td className="px-4 py-2.5 font-mono">{st.hs_code || "—"}</td>
                  <td className="px-4 py-2.5">{fmtCompactMoney(st.import_value_aoa, "AOA", intlLocale)}</td>
                  <td className="px-4 py-2.5">{fmtCompactMoney(st.import_value_usd, "USD", intlLocale)}</td>
                  <td className="px-4 py-2.5">{st.structure_pct.toFixed(2)}%</td>
                  <td className="px-4 py-2.5 font-semibold text-amber-700">
                    {st.yoy_growth >= 0 ? "+" : ""}{st.yoy_growth.toFixed(2)}%
                  </td>
                  <td className="px-4 py-2.5">
                    <Badge variant={st.data_status === "definitive" ? "success" : "warning"}>
                      {st.source} ·{" "}
                      {st.data_status === "definitive"
                        ? tri(locale, "Definitivo", "Definitive", "Définitif")
                        : tri(locale, "Preliminar", "Preliminary", "Préliminaire")}
                    </Badge>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}
