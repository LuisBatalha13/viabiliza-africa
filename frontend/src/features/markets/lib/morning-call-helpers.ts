export const DEFAULT_CHAPTERS = [
  "Bolsa (BODIVA)",
  "Petróleo & Gás",
  "Dívida Pública",
  "Câmbio",
  "Agenda",
  "Nossa Leitura",
] as const;

export type HistoryWindow = "3D" | "7D" | "1M";
export const HISTORY_WINDOWS: readonly HistoryWindow[] = ["3D", "7D", "1M"];
export const HISTORY_WINDOW_MS = 60_000; // 60 segundos por janela histórica (3D -> 7D -> 1M)
export const SPARK_REPLAY_MS = 12_000; // Replay automático dos mini-gráficos a cada 12 segundos
export const ASSET_CATEGORY_MS = 30_000; // Rotação automática Energia -> Commodities -> Minerais a cada 30 segundos
export const RAIL_MODE_MS = 25_000; // Rotação híbrida A+B na coluna vertical direita a cada 25 segundos

export type AssetCategory = "energy" | "commodities" | "minerals";
export type RightRailMode = "mixed" | "indicators" | "news";
export const RIGHT_RAIL_MODES: readonly RightRailMode[] = ["mixed", "indicators", "news"];
export const ASSET_CATEGORIES: readonly AssetCategory[] = ["energy", "commodities", "minerals"];
export const ENERGY_KEYS = new Set(["brent", "wti", "gas", "heating_oil", "gasoline", "coal"]);
export const MINERAL_KEYS = new Set(["gold", "copper", "silver", "platinum", "palladium", "diamonds"]);

export function extractSafeYoutubeEmbedId(rawUrl: string | null | undefined): string | null {
  if (!rawUrl) return null;
  try {
    const parsed = new URL(rawUrl);
    const host = parsed.hostname.toLowerCase();
    let id = "";
    if (host === "youtu.be") {
      id = parsed.pathname.replace("/", "").trim();
    } else if (host.endsWith("youtube.com")) {
      if (parsed.pathname.startsWith("/embed/")) {
        id = parsed.pathname.split("/embed/")[1]?.split("/")[0] ?? "";
      } else if (parsed.pathname.startsWith("/live/")) {
        id = parsed.pathname.split("/live/")[1]?.split("/")[0] ?? "";
      } else {
        id = parsed.searchParams.get("v") ?? "";
      }
    }
    return /^[A-Za-z0-9_-]{6,20}$/.test(id) ? id : null;
  } catch {
    return null;
  }
}

export function computeClientWatState(nowMs: number) {
  const watMs = nowMs + 3600_000;
  const wat = new Date(watMs);
  const wd = wat.getUTCDay();
  const isWeekday = wd >= 1 && wd <= 5;
  const curMin = wat.getUTCHours() * 60 + wat.getUTCMinutes();
  const startMin = 8 * 60;
  const endMin = 9 * 60 + 15;

  let state: "pre_market" | "live" | "post_market" | "weekend";
  const targetWat = new Date(watMs);
  if (isWeekday && curMin >= startMin && curMin < endMin) {
    state = "live";
  } else if (isWeekday && curMin < startMin) {
    state = "pre_market";
    targetWat.setUTCHours(8, 0, 0, 0);
  } else {
    state = isWeekday ? "post_market" : "weekend";
    do {
      targetWat.setUTCDate(targetWat.getUTCDate() + 1);
    } while (targetWat.getUTCDay() === 0 || targetWat.getUTCDay() === 6);
    targetWat.setUTCHours(8, 0, 0, 0);
  }

  const countdownSec = state === "live" ? 0 : Math.max(0, Math.floor((targetWat.getTime() - watMs) / 1000));
  const hh = String(Math.floor(countdownSec / 3600)).padStart(2, "0");
  const mm = String(Math.floor((countdownSec % 3600) / 60)).padStart(2, "0");
  const ss = String(countdownSec % 60).padStart(2, "0");
  const clock = `${String(wat.getUTCHours()).padStart(2, "0")}:${String(wat.getUTCMinutes()).padStart(2, "0")}:${String(wat.getUTCSeconds()).padStart(2, "0")} WAT`;

  const day = wat.getUTCDate();
  const monthsPt = [
    "JANEIRO", "FEVEREIRO", "MARÇO", "ABRIL", "MAIO", "JUNHO",
    "JULHO", "AGOSTO", "SETEMBRO", "OUTUBRO", "NOVEMBRO", "DEZEMBRO",
  ];
  const dateLabel = `${day} ${monthsPt[wat.getUTCMonth()]} ${wat.getUTCFullYear()}`;
  const countdownText = Number(hh) > 0 ? `${hh}:${mm}:${ss}` : `${mm}:${ss}`;

  return { state, countdownText, clock, dateLabel, isLive: state === "live" };
}

export function sliceHistoryWindow(
  series: Array<{ label: string; value: number }> | undefined,
  win: HistoryWindow,
): Array<{ label: string; value: number }> {
  if (!series || series.length === 0) return [];
  const count = win === "3D" ? 3 : win === "7D" ? 7 : 30;
  return series.slice(-count);
}

export function computeWindowDelta(
  series: Array<{ label: string; value: number }>,
  fallbackDelta?: number | null,
): number | null | undefined {
  if (series.length >= 2) {
    const first = series[0].value;
    const last = series[series.length - 1].value;
    if (first > 0 && Math.abs(last - first) > 1e-9) {
      return ((last - first) / first) * 100;
    }
  }
  return fallbackDelta;
}
