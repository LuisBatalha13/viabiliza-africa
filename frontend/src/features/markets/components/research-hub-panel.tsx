"use client";

import { useCallback, useEffect, useState } from "react";
import { BookOpen, Database, FileText, NotebookPen, Search, SlidersHorizontal, Trash2 } from "lucide-react";
import { toast } from "sonner";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardHeader } from "@/components/ui/card";
import { PageLoader } from "@/components/ui/spinner";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import { marketsApi } from "@/lib/api/markets-api";
import type {
  MarketCompany,
  MarketResearchBrief,
  MarketResearchNote,
} from "@/lib/types/markets";

const LOCAL_RESEARCH_NOTES_KEY = "viabiliza_markets_research_notes_v1";

function loadLocalNotes(): MarketResearchNote[] {
  if (typeof window === "undefined") return [];
  try {
    const raw = window.localStorage.getItem(LOCAL_RESEARCH_NOTES_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed : [];
  } catch {
    return [];
  }
}

function saveLocalNotes(notes: MarketResearchNote[]) {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.setItem(LOCAL_RESEARCH_NOTES_KEY, JSON.stringify(notes.slice(0, 50)));
  } catch {
    // ignorar quota
  }
}

export function ResearchHubPanel({
  companies,
  onSelectTicker,
}: {
  companies: MarketCompany[];
  onSelectTicker?: (ticker: string) => void;
}) {
  const { locale, intlLocale } = useI18n();
  const t3 = (pt: string, en: string, fr: string) => tri(locale, pt, en, fr);

  const [loading, setLoading] = useState(true);
  const [category, setCategory] = useState("all");
  const [exchange, setExchange] = useState("ALL");
  const [query, setQuery] = useState("");
  const [debouncedQuery, setDebouncedQuery] = useState("");

  useEffect(() => {
    const t = window.setTimeout(() => setDebouncedQuery(query), 300);
    return () => window.clearTimeout(t);
  }, [query]);

  const [categories, setCategories] = useState<Array<{ id: string; label_pt: string; label_en: string; label_fr: string }>>([]);
  const [briefs, setBriefs] = useState<MarketResearchBrief[]>([]);
  const [notes, setNotes] = useState<MarketResearchNote[]>([]);
  const [notesMigrationReq, setNotesMigrationReq] = useState(false);

  // Formulário Nova Tese / Nota Analítica
  const [noteTicker, setNoteTicker] = useState("BAIAAAAA");
  const [noteStance, setNoteStance] = useState<"bullish" | "neutral" | "bearish">("bullish");
  const [noteTarget, setNoteTarget] = useState<string>("108500");
  const [noteTitle, setNoteTitle] = useState("");
  const [noteBody, setNoteBody] = useState("");
  const [savingNote, setSavingNote] = useState(false);

  const loadHub = useCallback(async () => {
    try {
      const res = await marketsApi.getResearchHub({
        category,
        exchange,
        q: debouncedQuery.trim() || undefined,
      });
      setCategories(res.categories || []);
      setBriefs(res.items || []);
      if (res.notes_migration_required) {
        setNotesMigrationReq(true);
        setNotes(loadLocalNotes());
      } else {
        setNotesMigrationReq(false);
        setNotes(res.user_notes || []);
      }
    } catch (err) {
      toast.error(err instanceof Error ? err.message : t3("Erro ao carregar Centro de Research", "Failed to load Research Hub", "Erreur Research Hub"));
    } finally {
      setLoading(false);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [category, exchange, debouncedQuery]);

  useEffect(() => {
    void loadHub();
  }, [loadHub]);

  async function handleSaveNote(e: React.FormEvent) {
    e.preventDefault();
    if (!noteTitle.trim() || !noteBody.trim()) {
      toast.error(t3("Preencha título e texto da tese.", "Title and thesis body are required.", "Titre et texte requis."));
      return;
    }
    setSavingNote(true);
    try {
      const res = await marketsApi.saveResearchNote({
        ticker: noteTicker,
        stance: noteStance,
        target_price: noteTarget ? Number(noteTarget) : null,
        title: noteTitle.trim(),
        thesis_body: noteBody.trim(),
      });
      if (res.migration_required) {
        const localNote: MarketResearchNote = {
          id: `local-note-${Date.now()}`,
          ticker: noteTicker,
          stance: noteStance,
          target_price: noteTarget ? Number(noteTarget) : null,
          title: noteTitle.trim(),
          thesis_body: noteBody.trim(),
          updated_at: new Date().toISOString(),
        };
        const next = [localNote, ...loadLocalNotes()];
        saveLocalNotes(next);
        setNotes(next);
        toast.info(
          t3(
            "Nota guardada localmente (aplique SQL 070 para sincronização Supabase).",
            "Saved locally (apply SQL 070 for Supabase sync).",
            "Enregistré localement (appliquez SQL 070).",
          ),
        );
      } else {
        setNotes((prev) => [res.item, ...prev]);
        toast.success(t3("Tese analítica publicada no seu caderno.", "Analyst thesis saved.", "Thèse enregistrée."));
      }
      setNoteTitle("");
      setNoteBody("");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : t3("Erro ao guardar tese", "Error saving note", "Erreur sauvegarde"));
    } finally {
      setSavingNote(false);
    }
  }

  async function handleDeleteNote(id: string) {
    if (id.startsWith("local-note-")) {
      const next = loadLocalNotes().filter((x) => x.id !== id);
      saveLocalNotes(next);
      setNotes(next);
      return;
    }
    try {
      await marketsApi.deleteResearchNote(id);
      setNotes((prev) => prev.filter((x) => x.id !== id));
      toast.success(t3("Nota removida.", "Note deleted.", "Note supprimée."));
    } catch (err) {
      toast.error(err instanceof Error ? err.message : t3("Erro ao apagar nota", "Delete failed", "Erreur suppression"));
    }
  }

  function localizedTitle(b: MarketResearchBrief) {
    return locale === "en" ? b.title_en : locale === "fr" ? b.title_fr : b.title_pt;
  }

  function localizedSummary(b: MarketResearchBrief) {
    return locale === "en" ? b.summary_en : locale === "fr" ? b.summary_fr : b.summary_pt;
  }

  return (
    <div className="space-y-5">
      <Card variant="panel">
        <CardHeader
          title={t3("Centro de Research Institucional, Factbooks BODIVA & Notas de Teses", "Institutional Research Hub, BODIVA Factbooks & Analyst Thesis Notes", "Centre de Recherche Institutionnelle & Notes")}
          description={t3(
            "Consulte briefings sectoriais, notas da curva soberana (Lei n.º 14/25) e mantenha o seu caderno privado de preços-alvo por emitente.",
            "Browse sector briefings, sovereign curve notes (Law 14/25) and maintain your private issuer thesis log.",
            "Consultez les notes sectorielles, courbe souveraine (Loi 14/25) et gérez vos thèses d'investissement.",
          )}
        />

        <div className="grid gap-3 md:grid-cols-4">
          <div className="relative md:col-span-2">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder={t3("Pesquisar ticker, emitente, BNA, OTNR...", "Search ticker, issuer, BNA, OTNR...", "Rechercher ticker, émetteur...")}
              className="h-9 w-full rounded-lg border border-slate-300 bg-white pl-9 pr-3 text-xs text-slate-800"
            />
          </div>
          <select
            value={category}
            onChange={(e) => setCategory(e.target.value)}
            className="h-9 rounded-lg border border-slate-300 bg-white px-2.5 text-xs text-slate-800"
          >
            {categories.map((cat) => (
              <option key={cat.id} value={cat.id}>
                {tri(locale, cat.label_pt, cat.label_en, cat.label_fr)}
              </option>
            ))}
          </select>
          <select
            value={exchange}
            onChange={(e) => setExchange(e.target.value)}
            className="h-9 rounded-lg border border-slate-300 bg-white px-2.5 text-xs text-slate-800"
          >
            <option value="ALL">{t3("Todas as Bolsas", "All Exchanges", "Toutes Bourses")}</option>
            <option value="BODIVA">BODIVA (Angola)</option>
            <option value="JSE">{t3("JSE (África do Sul)", "JSE (South Africa)", "JSE (Afrique du Sud)")}</option>
            {Array.from(new Set(companies.map((c) => c.exchange_code)))
              .filter((ex) => ex && ex !== "BODIVA" && ex !== "JSE")
              .sort()
              .map((ex) => (
                <option key={ex} value={ex}>
                  {ex}
                </option>
              ))}
          </select>
        </div>
      </Card>

      {loading ? (
        <PageLoader layout="section" />
      ) : (
        <div className="grid gap-5 lg:grid-cols-12">
          {/* Biblioteca de Research Institucional */}
          <div className="space-y-3 lg:col-span-7">
            {briefs.length === 0 ? (
              <Card variant="panel" className="py-10 text-center text-xs text-slate-500">
                <BookOpen className="mx-auto h-8 w-8 text-slate-300" />
                <p className="mt-2">{t3("Nenhum relatório corresponde ao filtro.", "No research note matches your filter.", "Aucun rapport trouvé.")}</p>
              </Card>
            ) : (
              briefs.map((b) => (
                <Card key={b.id} variant="panel">
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div className="flex flex-wrap items-center gap-2">
                      <Badge variant="info">{b.exchange_code}</Badge>
                      <button
                        type="button"
                        onClick={() => onSelectTicker?.(b.ticker)}
                        className="font-mono text-xs font-extrabold text-[#0B2265] hover:underline"
                      >
                        {b.ticker}
                      </button>
                      <Badge variant="success">{b.rating}</Badge>
                      <span className="text-[11px] text-slate-500">{b.published_date}</span>
                    </div>
                    <div className="text-right font-mono text-xs">
                      <span className="text-slate-500">{t3("Alvo:", "Target:", "Cible:")} </span>
                      <strong className="text-[#0B2265]">
                        {b.target_price_native.toLocaleString(intlLocale, { maximumFractionDigits: 2 })} {b.currency}
                      </strong>
                    </div>
                  </div>

                  <h3 className="mt-2 text-sm font-bold text-[#0a1a2e]">{localizedTitle(b)}</h3>
                  <p className="mt-1.5 text-xs leading-relaxed text-slate-600">{localizedSummary(b)}</p>

                  {b.catalysts?.length ? (
                    <ul className="mt-2.5 space-y-1 rounded-lg border border-slate-100 bg-slate-50/80 p-2.5 text-[11px] text-slate-700">
                      {b.catalysts.map((c) => (
                        <li key={c} className="flex items-start gap-1.5">
                          <SlidersHorizontal className="mt-0.5 h-3 w-3 shrink-0 text-amber-600" />
                          <span>{c}</span>
                        </li>
                      ))}
                    </ul>
                  ) : null}

                  <p className="mt-2 flex items-center gap-1.5 text-[10px] text-slate-500">
                    <FileText className="h-3 w-3" />
                    {b.source}
                  </p>
                </Card>
              ))
            )}
          </div>

          {/* Caderno Privado de Teses do Analista */}
          <div className="space-y-4 lg:col-span-5">
            <Card variant="panel">
              <CardHeader
                title={t3("Nova Tese / Nota Analítica", "New Analyst Thesis / Note", "Nouvelle Thèse d'Investissement")}
                description={t3("Registe preço-alvo, convicção e tese para comités de investimento.", "Log target price, stance and thesis for investment committees.", "Enregistrez votre cible et thèse pour le comité.")}
              />

              {notesMigrationReq ? (
                <div className="mb-3 rounded-lg border border-amber-300 bg-amber-50 px-3 py-2 text-[11px] text-amber-900">
                  <Database className="mr-1 inline h-3.5 w-3.5" />
                  {t3(
                    "Modo local ativo até executar SQL 070_markets_portfolios_and_research.sql.",
                    "Local storage active until SQL 070 is executed.",
                    "Stockage local actif jusqu'à exécution SQL 070.",
                  )}
                </div>
              ) : null}

              <form onSubmit={handleSaveNote} className="space-y-2.5 text-xs">
                <div className="grid grid-cols-3 gap-2">
                  <div>
                    <label className="mb-1 block text-[11px] font-semibold text-slate-600">Ticker</label>
                    <select
                      value={noteTicker}
                      onChange={(e) => setNoteTicker(e.target.value)}
                      className="h-8 w-full rounded-lg border border-slate-300 bg-white px-2 text-xs"
                    >
                      {companies.map((c) => (
                        <option key={c.ticker} value={c.ticker}>
                          {c.ticker}
                        </option>
                      ))}
                      <option value="AO-OTNR-4Y">AO-OTNR-4Y</option>
                      <option value="AO-OTME-USD-3Y">AO-OTME-USD-3Y</option>
                    </select>
                  </div>
                  <div>
                    <label className="mb-1 block text-[11px] font-semibold text-slate-600">{t3("Convicção", "Stance", "Position")}</label>
                    <select
                      value={noteStance}
                      onChange={(e) => setNoteStance(e.target.value as "bullish" | "neutral" | "bearish")}
                      className="h-8 w-full rounded-lg border border-slate-300 bg-white px-2 text-xs"
                    >
                      <option value="bullish">{t3("Bullish / Compra", "Bullish / Buy", "Haussier / Achat")}</option>
                      <option value="neutral">{t3("Neutral / Manter", "Neutral / Hold", "Neutre / Conserver")}</option>
                      <option value="bearish">{t3("Bearish / Reduzir", "Bearish / Reduce", "Baissier / Réduire")}</option>
                    </select>
                  </div>
                  <div>
                    <label className="mb-1 block text-[11px] font-semibold text-slate-600">{t3("Preço-Alvo", "Target Price", "Cours Cible")}</label>
                    <input
                      type="number"
                      step="any"
                      value={noteTarget}
                      onChange={(e) => setNoteTarget(e.target.value)}
                      className="h-8 w-full rounded-lg border border-slate-300 px-2 font-mono text-xs"
                    />
                  </div>
                </div>

                <div>
                  <label className="mb-1 block text-[11px] font-semibold text-slate-600">{t3("Título da Tese", "Thesis Title", "Titre")}</label>
                  <input
                    type="text"
                    value={noteTitle}
                    onChange={(e) => setNoteTitle(e.target.value)}
                    placeholder={t3("Ex.: Acumular BAI antes de dividendos Q1", "Ex.: Accumulate BAI ahead of Q1 dividends", "Ex. : Accumuler BAI...")}
                    className="h-8 w-full rounded-lg border border-slate-300 px-2.5 text-xs"
                  />
                </div>

                <div>
                  <label className="mb-1 block text-[11px] font-semibold text-slate-600">{t3("Fundamentação & Riscos", "Rationale & Risks", "Analyse & Risques")}</label>
                  <textarea
                    rows={3}
                    value={noteBody}
                    onChange={(e) => setNoteBody(e.target.value)}
                    placeholder={t3("Descreva múltiplos, exposição soberana, liquidez e catalisadores...", "Describe multiples, sovereign exposure, liquidity and catalysts...", "Décrivez multiples et catalyseurs...")}
                    className="w-full rounded-lg border border-slate-300 p-2 text-xs"
                  />
                </div>

                <Button type="submit" size="sm" className="w-full" disabled={savingNote}>
                  <NotebookPen className="mr-1.5 h-3.5 w-3.5" />
                  {savingNote ? t3("A publicar...", "Saving...", "Enregistrement...") : t3("Guardar Tese Analítica", "Save Analyst Thesis", "Enregistrer la Thèse")}
                </Button>
              </form>
            </Card>

            <Card variant="panel">
              <CardHeader
                title={t3(`Minhas Notas (${notes.length})`, `My Notes (${notes.length})`, `Mes Notes (${notes.length})`)}
              />
              {notes.length === 0 ? (
                <p className="py-4 text-center text-xs text-slate-500">
                  {t3("Ainda sem notas guardadas.", "No saved thesis notes yet.", "Aucune note enregistrée.")}
                </p>
              ) : (
                <div className="space-y-2.5">
                  {notes.map((n) => (
                    <div key={n.id} className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-xs">
                      <div className="flex items-center justify-between gap-2">
                        <div className="flex items-center gap-1.5">
                          <span className="font-mono font-bold text-[#0B2265]">{n.ticker}</span>
                          <Badge variant={n.stance === "bullish" ? "success" : n.stance === "bearish" ? "danger" : "warning"}>
                            {n.stance}
                          </Badge>
                          {n.target_price ? (
                            <span className="font-mono text-[11px] text-slate-600">
                              → {n.target_price.toLocaleString(intlLocale)}
                            </span>
                          ) : null}
                        </div>
                        <button
                          type="button"
                          onClick={() => void handleDeleteNote(n.id)}
                          className="text-slate-400 hover:text-rose-600"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </div>
                      <p className="mt-1 font-bold text-slate-800">{n.title}</p>
                      <p className="mt-1 whitespace-pre-line text-[11px] text-slate-600">{n.thesis_body}</p>
                    </div>
                  ))}
                </div>
              )}
            </Card>
          </div>
        </div>
      )}
    </div>
  );
}
