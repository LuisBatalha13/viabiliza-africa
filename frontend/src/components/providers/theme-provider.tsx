"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
} from "react";

export type AppTheme =
  | "light"
  | "minimal_light"
  | "dark"
  | "minimal_dark"
  | "system"
  | "aurora"
  | "comfar"
  | "ubuntu";

export type ResolvedTheme = Exclude<AppTheme, "system">;

export interface ThemeMeta {
  id: AppTheme;
  shortLabel: string;
  shortLabelEn?: string;
  shortLabelFr?: string;
  labelPt: string;
  labelEn: string;
  labelFr: string;
  descPt: string;
  descEn: string;
  descFr: string;
  bgSwatch: string;
  tileSwatch: string;
  accentSwatch: string;
  isDark: boolean;
}

export const THEME_OPTIONS: ThemeMeta[] = [
  {
    id: "light",
    shortLabel: "Claro",
    shortLabelEn: "Light",
    shortLabelFr: "Clair",
    labelPt: "Modo Claro",
    labelEn: "Light Mode",
    labelFr: "Mode Clair",
    descPt: "Institucional clássico",
    descEn: "Classic institutional",
    descFr: "Institutionnel classique",
    bgSwatch: "#F1F5F9",
    tileSwatch: "#FFFFFF",
    accentSwatch: "#0D9488",
    isDark: false,
  },
  {
    id: "minimal_light",
    shortLabel: "Minimal",
    labelPt: "Branco Minimalista",
    labelEn: "Minimal Light",
    labelFr: "Blanc Minimaliste",
    descPt: "Inter & Escala Fintech",
    descEn: "Inter & Clean Fintech",
    descFr: "Inter & Fintech Épuré",
    bgSwatch: "#FAFAFA",
    tileSwatch: "#FFFFFF",
    accentSwatch: "#0F766E",
    isDark: false,
  },
  {
    id: "dark",
    shortLabel: "Dark",
    labelPt: "Modo Escuro",
    labelEn: "Dark Mode",
    labelFr: "Mode Sombre",
    descPt: "Slate nocturno confortável",
    descEn: "Comfortable dark slate",
    descFr: "Ardoise nocturne douce",
    bgSwatch: "#0F1312",
    tileSwatch: "#161C1A",
    accentSwatch: "#059669",
    isDark: true,
  },
  {
    id: "minimal_dark",
    shortLabel: "Carbon",
    labelPt: "Escuro Minimalista",
    labelEn: "Minimal Dark",
    labelFr: "Sombre Minimaliste",
    descPt: "Carvão arquitetónico & Esmeralda",
    descEn: "Architectural charcoal & emerald",
    descFr: "Charbon architectural & Émeraude",
    bgSwatch: "#111413",
    tileSwatch: "#161A19",
    accentSwatch: "#059669",
    isDark: true,
  },
  {
    id: "system",
    shortLabel: "Auto",
    labelPt: "Sistema Automático",
    labelEn: "System Auto",
    labelFr: "Système Auto",
    descPt: "Adapta-se ao dispositivo",
    descEn: "Matches device OS",
    descFr: "Suit l'appareil",
    bgSwatch: "#64748B",
    tileSwatch: "#E2E8F0",
    accentSwatch: "#0EA5E9",
    isDark: false,
  },
  {
    id: "aurora",
    shortLabel: "Glass",
    labelPt: "Vidro Fumado",
    labelEn: "Smoked Glass",
    labelFr: "Verre Fumé",
    descPt: "Vidro fumado arquitetónico",
    descEn: "Architectural smoked glass",
    descFr: "Verre fumé architectural",
    bgSwatch: "#121618",
    tileSwatch: "#1E2628",
    accentSwatch: "#059669",
    isDark: true,
  },
  {
    id: "comfar",
    shortLabel: "COMFAR 4",
    labelPt: "COMFAR 4 (UNIDO)",
    labelEn: "COMFAR 4 (UNIDO Teal)",
    labelFr: "COMFAR 4 (ONUDI)",
    descPt: "Azul petróleo de alto contraste",
    descEn: "High-contrast UNIDO teal",
    descFr: "Bleu pétrole haut contraste",
    bgSwatch: "#062F44",
    tileSwatch: "#0B425E",
    accentSwatch: "#0284C7",
    isDark: true,
  },
  {
    id: "ubuntu",
    shortLabel: "Ubuntu",
    labelPt: "Ubuntu (Yaru)",
    labelEn: "Ubuntu (Yaru)",
    labelFr: "Ubuntu (Yaru)",
    descPt: "Beringela & Laranja nítido",
    descEn: "Aubergine & crisp orange",
    descFr: "Aubergine & Orange net",
    bgSwatch: "#240018",
    tileSwatch: "#380D2B",
    accentSwatch: "#FB923C",
    isDark: true,
  },
];

const DARK_THEMES = new Set<ResolvedTheme>(["dark", "minimal_dark", "aurora", "comfar", "ubuntu"]);
const STORAGE_KEY = "viabiliza-theme";

function detectSystemTheme(): ResolvedTheme {
  if (typeof window !== "undefined" && window.matchMedia?.("(prefers-color-scheme: dark)").matches) {
    return "dark";
  }
  return "light";
}

function applyDocumentTheme(theme: AppTheme, systemDark: boolean): ResolvedTheme {
  const resolved: ResolvedTheme = theme === "system" ? (systemDark ? "dark" : "light") : theme;
  const isDark = DARK_THEMES.has(resolved);
  if (typeof document !== "undefined") {
    document.documentElement.dataset.theme = theme;
    document.documentElement.dataset.themeResolved = resolved;
    document.documentElement.dataset.themeMode = isDark ? "dark" : "light";
    document.documentElement.classList.toggle("dark", isDark);
    document.documentElement.style.colorScheme = isDark ? "dark" : "light";
  }
  return resolved;
}

interface ThemeContextValue {
  theme: AppTheme;
  resolvedTheme: ResolvedTheme;
  isDark: boolean;
  setTheme: (next: AppTheme) => void;
}

const ThemeContext = createContext<ThemeContextValue>({
  theme: "comfar",
  resolvedTheme: "comfar",
  isDark: true,
  setTheme: () => {},
});

export function ThemeProvider({ children }: { children: React.ReactNode }) {
  const [theme, setThemeState] = useState<AppTheme>("comfar");
  const [systemDark, setSystemDark] = useState(false);

  useEffect(() => {
    const mq = window.matchMedia?.("(prefers-color-scheme: dark)");
    const sysIsDark = Boolean(mq?.matches);
    setSystemDark(sysIsDark);

    let initial: AppTheme = "comfar";
    try {
      const saved = localStorage.getItem(STORAGE_KEY) as AppTheme | null;
      if (saved && THEME_OPTIONS.some((o) => o.id === saved)) {
        initial = saved;
      }
    } catch {
      initial = "comfar";
    }
    setThemeState(initial);
    applyDocumentTheme(initial, sysIsDark);

    if (!mq) return undefined;
    const onChange = (e: MediaQueryListEvent) => {
      setSystemDark(e.matches);
      setThemeState((cur) => {
        applyDocumentTheme(cur, e.matches);
        return cur;
      });
    };
    mq.addEventListener("change", onChange);
    return () => mq.removeEventListener("change", onChange);
  }, []);

  const setTheme = useCallback(
    (next: AppTheme) => {
      setThemeState(next);
      try {
        localStorage.setItem(STORAGE_KEY, next);
      } catch {
        // ignore storage failure
      }
      applyDocumentTheme(next, detectSystemTheme() === "dark" || systemDark);
    },
    [systemDark],
  );

  const resolvedTheme: ResolvedTheme = theme === "system" ? (systemDark ? "dark" : "light") : theme;
  const isDark = DARK_THEMES.has(resolvedTheme);

  const value = useMemo(
    () => ({ theme, resolvedTheme, isDark, setTheme }),
    [theme, resolvedTheme, isDark, setTheme],
  );

  return <ThemeContext.Provider value={value}>{children}</ThemeContext.Provider>;
}

export function useTheme() {
  return useContext(ThemeContext);
}
