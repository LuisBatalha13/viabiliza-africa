const ACCESS_KEY = "va_access_token";
const REFRESH_KEY = "va_refresh_token";
const USER_ROLE_KEY = "va_user_role";

function cookieSuffix(maxAge: number): string {
  const isHttps = typeof window !== "undefined" && window.location.protocol === "https:";
  return `; path=/; max-age=${maxAge}; samesite=lax${isHttps ? "; Secure" : ""}`;
}

export const tokenStore = {
  getAccessToken(): string | null {
    if (typeof window === "undefined") return null;
    return localStorage.getItem(ACCESS_KEY);
  },
  getRefreshToken(): string | null {
    if (typeof window === "undefined") return null;
    return localStorage.getItem(REFRESH_KEY);
  },
  getRole(): string | null {
    if (typeof window === "undefined") return null;
    return localStorage.getItem(USER_ROLE_KEY);
  },
  setSession(accessToken: string, _refreshToken: string | undefined | null, role: string) {
    if (typeof window === "undefined") return;
    localStorage.setItem(ACCESS_KEY, accessToken);
    // V-SEC-07 Fase 2: nunca persistir refresh_token em localStorage (apenas cookie HttpOnly)
    localStorage.removeItem(REFRESH_KEY);
    localStorage.setItem(USER_ROLE_KEY, role);
    const suffix = cookieSuffix(604800);
    document.cookie = `va_access_token=${encodeURIComponent(accessToken)}${suffix}`;
    document.cookie = `va_user_role=${encodeURIComponent(role)}${suffix}`;
  },
  clear() {
    if (typeof window === "undefined") return;
    localStorage.removeItem(ACCESS_KEY);
    localStorage.removeItem(REFRESH_KEY);
    localStorage.removeItem(USER_ROLE_KEY);
    const suffix = cookieSuffix(0);
    document.cookie = `va_access_token=${suffix}`;
    document.cookie = `va_user_role=${suffix}`;
  },
};
