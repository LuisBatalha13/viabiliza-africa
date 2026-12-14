"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";

export interface UserPreferences {
  autoShowScreenGuides: boolean;
  voiceAutoRead: boolean;
  voiceRate: number;
  soundEffects: boolean;
  seenGuides: string[];
}

export const PREFERENCES_STORAGE_KEY = "va-user-preferences-v1";
const PRODUCT_TOUR_STORAGE_KEY = "va-product-tour-v1";

const DEFAULT_PREFERENCES: UserPreferences = {
  autoShowScreenGuides: true,
  voiceAutoRead: false,
  voiceRate: 1.0,
  soundEffects: true,
  seenGuides: [],
};

interface PreferencesContextValue {
  preferences: UserPreferences;
  ready: boolean;
  updatePreferences: (patch: Partial<UserPreferences>) => void;
  markGuideSeen: (guideId: string) => void;
  silenceAllAutoGuides: () => void;
  enableAutoGuides: () => void;
  resetAllGuides: () => void;
}

const PreferencesContext = createContext<PreferencesContextValue | null>(null);

function normalizePreferences(raw: unknown): UserPreferences {
  if (!raw || typeof raw !== "object") return DEFAULT_PREFERENCES;
  const obj = raw as Record<string, unknown>;
  return {
    autoShowScreenGuides:
      typeof obj.autoShowScreenGuides === "boolean"
        ? obj.autoShowScreenGuides
        : DEFAULT_PREFERENCES.autoShowScreenGuides,
    voiceAutoRead:
      typeof obj.voiceAutoRead === "boolean" ? obj.voiceAutoRead : DEFAULT_PREFERENCES.voiceAutoRead,
    voiceRate:
      typeof obj.voiceRate === "number" && obj.voiceRate >= 0.7 && obj.voiceRate <= 1.5
        ? obj.voiceRate
        : DEFAULT_PREFERENCES.voiceRate,
    soundEffects:
      typeof obj.soundEffects === "boolean" ? obj.soundEffects : DEFAULT_PREFERENCES.soundEffects,
    seenGuides: Array.isArray(obj.seenGuides)
      ? obj.seenGuides.filter((x): x is string => typeof x === "string")
      : DEFAULT_PREFERENCES.seenGuides,
  };
}

export function isSoundEffectsEnabled(): boolean {
  if (typeof window === "undefined") return true;
  try {
    const raw = localStorage.getItem(PREFERENCES_STORAGE_KEY);
    if (!raw) return true;
    return normalizePreferences(JSON.parse(raw)).soundEffects;
  } catch {
    return true;
  }
}

export function PreferencesProvider({ children }: { children: ReactNode }) {
  const [preferences, setPreferences] = useState<UserPreferences>(DEFAULT_PREFERENCES);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    try {
      const raw = localStorage.getItem(PREFERENCES_STORAGE_KEY);
      if (raw) {
        setPreferences(normalizePreferences(JSON.parse(raw)));
      }
    } catch {
      // ignora payload inválido no storage
    } finally {
      setReady(true);
    }
  }, []);

  const persist = useCallback((updater: (prev: UserPreferences) => UserPreferences) => {
    setPreferences((prev) => {
      const next = updater(prev);
      try {
        localStorage.setItem(PREFERENCES_STORAGE_KEY, JSON.stringify(next));
      } catch {
        // storage bloqueado (modo privado)
      }
      return next;
    });
  }, []);

  const updatePreferences = useCallback(
    (patch: Partial<UserPreferences>) => {
      persist((prev) => normalizePreferences({ ...prev, ...patch }));
    },
    [persist],
  );

  const markGuideSeen = useCallback(
    (guideId: string) => {
      persist((prev) => {
        if (prev.seenGuides.includes(guideId)) return prev;
        return { ...prev, seenGuides: [...prev.seenGuides, guideId] };
      });
    },
    [persist],
  );

  const silenceAllAutoGuides = useCallback(() => {
    persist((prev) => ({ ...prev, autoShowScreenGuides: false }));
  }, [persist]);

  const enableAutoGuides = useCallback(() => {
    persist((prev) => ({ ...prev, autoShowScreenGuides: true }));
  }, [persist]);

  const resetAllGuides = useCallback(() => {
    try {
      localStorage.removeItem(PRODUCT_TOUR_STORAGE_KEY);
    } catch {
      // ignorar
    }
    persist((prev) => ({ ...prev, autoShowScreenGuides: true, seenGuides: [] }));
  }, [persist]);

  const value = useMemo(
    () => ({
      preferences,
      ready,
      updatePreferences,
      markGuideSeen,
      silenceAllAutoGuides,
      enableAutoGuides,
      resetAllGuides,
    }),
    [
      preferences,
      ready,
      updatePreferences,
      markGuideSeen,
      silenceAllAutoGuides,
      enableAutoGuides,
      resetAllGuides,
    ],
  );

  return <PreferencesContext.Provider value={value}>{children}</PreferencesContext.Provider>;
}

export function usePreferences(): PreferencesContextValue {
  const ctx = useContext(PreferencesContext);
  if (!ctx) {
    return {
      preferences: DEFAULT_PREFERENCES,
      ready: false,
      updatePreferences: () => {},
      markGuideSeen: () => {},
      silenceAllAutoGuides: () => {},
      enableAutoGuides: () => {},
      resetAllGuides: () => {},
    };
  }
  return ctx;
}
