"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
} from "react";

export type AppTheme = "comfar" | "light" | "dark" | "ubuntu";

export interface ThemeMeta {
  id: AppTheme;
  labelPt: string;
  labelEn: string;
  bgSwatch: string;
  tileSwatch: string;
  accentSwatch: string;
}

export const THEME_OPTIONS: ThemeMeta[] = [
  {
    id: "comfar",
    labelPt: "COMFAR 4 (Azul Petróleo)",
    labelEn: "COMFAR 4 (UNIDO Teal)",
    bgSwatch: "#083D56",
    tileSwatch: "#135574",
    accentSwatch: "#E46C32",
  },
  {
    id: "light",
    labelPt: "Claro Institucional",
    labelEn: "Institutional Light",
    bgSwatch: "#F1F5F9",
    tileSwatch: "#0B4F6C",
    accentSwatch: "#00777F",
  },
  {
    id: "dark",
    labelPt: "Modo Escuro (Dark)",
    labelEn: "Dark Mode",
    bgSwatch: "#0B1120",
    tileSwatch: "#1E293B",
    accentSwatch: "#10B981",
  },
  {
    id: "ubuntu",
    labelPt: "Ubuntu (Yaru Aubergine)",
    labelEn: "Ubuntu (Yaru Theme)",
    bgSwatch: "#2C001E",
    tileSwatch: "#4A173B",
    accentSwatch: "#E95420",
  },
];

const STORAGE_KEY = "viabiliza-theme";

interface ThemeContextValue {
  theme: AppTheme;
  setTheme: (next: AppTheme) => void;
}

const ThemeContext = createContext<ThemeContextValue>({
  theme: "comfar",
  setTheme: () => {},
});

export function ThemeProvider({ children }: { children: React.ReactNode }) {
  const [theme, setThemeState] = useState<AppTheme>("comfar");

  useEffect(() => {
    try {
      const saved = localStorage.getItem(STORAGE_KEY) as AppTheme | null;
      if (saved && THEME_OPTIONS.some((o) => o.id === saved)) {
        setThemeState(saved);
        document.documentElement.dataset.theme = saved;
      } else {
        document.documentElement.dataset.theme = "comfar";
      }
    } catch {
      document.documentElement.dataset.theme = "comfar";
    }
  }, []);

  const setTheme = useCallback((next: AppTheme) => {
    setThemeState(next);
    try {
      localStorage.setItem(STORAGE_KEY, next);
      document.documentElement.dataset.theme = next;
    } catch {
      // ignore storage failure
    }
  }, []);

  const value = useMemo(() => ({ theme, setTheme }), [theme, setTheme]);

  return <ThemeContext.Provider value={value}>{children}</ThemeContext.Provider>;
}

export function useTheme() {
  return useContext(ThemeContext);
}
