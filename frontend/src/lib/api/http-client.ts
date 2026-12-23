import { getStoredLocale, type AppLocale } from "@/i18n";
import { tri } from "@/i18n/tri";
import { tokenStore } from "@/lib/auth/token-store";
import type { ApiErrorShape } from "@/lib/types/auth";

function activeLocale(): AppLocale {
  return getStoredLocale();
}

function l3(pt: string, en: string, fr: string): string {
  return tri(activeLocale(), pt, en, fr);
}

const PUBLIC_NO_REDIRECT_PREFIXES = [
  "/login",
  "/signup",
  "/recover-password",
  "/recuperar-password",
  "/reset-password",
  "/pending-approval",
  "/markets",
  "/bolsa",
  "/planos",
  "/summit",
  "/privacidade",
  "/termos",
  "/verify",
];

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL?.trim() || "/api/v1";

export class ApiError extends Error {
  status: number;
  code?: string;
  email?: string;
  details?: Record<string, string[]>;

  constructor(
    message: string,
    status: number,
    details?: Record<string, string[]>,
    code?: string,
    email?: string,
  ) {
    super(message);
    this.status = status;
    this.details = details;
    this.code = code;
    this.email = email;
  }
}

type HttpMethod = "GET" | "POST" | "PUT" | "PATCH" | "DELETE";

let refreshPromise: Promise<boolean> | null = null;

const REQUEST_TIMEOUT_MS = 120_000;

function isTimeoutError(error: unknown): boolean {
  return (
    error instanceof DOMException && error.name === "TimeoutError"
  ) || (error instanceof Error && error.name === "TimeoutError");
}

function fetchWithTimeout(input: RequestInfo | URL, init?: RequestInit): Promise<Response> {
  if (typeof AbortSignal !== "undefined" && "timeout" in AbortSignal) {
    return fetch(input, {
      ...init,
      signal: AbortSignal.timeout(REQUEST_TIMEOUT_MS),
    }).catch((error) => {
      if (isTimeoutError(error)) {
        throw new ApiError(
          l3(
            "O servidor demorou demasiado a responder (timeout). Verifique a ligação e tente novamente.",
            "Server timed out. Check your connection and try again.",
            "Le serveur a mis trop de temps à répondre. Vérifiez votre connexion et réessayez.",
          ),
          408,
        );
      }
      throw error;
    });
  }
  return fetch(input, init);
}

async function parseJsonSafe(response: Response) {
  try {
    return (await response.json()) as ApiErrorShape | Record<string, unknown>;
  } catch {
    return {};
  }
}

function buildHeaders(withAuth: boolean, contentType?: string, isAuthPath = false): HeadersInit {
  const headers: HeadersInit = {
    "bypass-tunnel-reminder": "true",
    "Accept-Language": activeLocale(),
  };
  if (contentType) headers["Content-Type"] = contentType;
  if (isAuthPath) headers["X-Requested-With"] = "viabiliza-web";
  if (withAuth) {
    const accessToken = tokenStore.getAccessToken();
    if (accessToken) headers["Authorization"] = `Bearer ${accessToken}`;
  }
  return headers;
}

async function tryRefreshToken(): Promise<boolean> {
  // V-SEC-07 (dual-mode): envia cookie HttpOnly same-origin + header CSRF, mantendo fallback body
  const refreshToken = tokenStore.getRefreshToken();

  if (!refreshPromise) {
    refreshPromise = fetchWithTimeout(`${API_BASE_URL}/auth/refresh`, {
      method: "POST",
      credentials: "include",
      headers: {
        "Content-Type": "application/json",
        "X-Requested-With": "viabiliza-web",
      },
      body: JSON.stringify(refreshToken ? { refresh_token: refreshToken } : {}),
    })
      .then(async (response) => {
        if (!response.ok) throw new Error("refresh failed");
        const data = (await response.json()) as {
          access_token: string;
          refresh_token?: string;
        };
        const role = tokenStore.getRole() ?? "user";
        tokenStore.setSession(data.access_token, data.refresh_token, role);
        return true;
      })
      .catch(() => {
        tokenStore.clear();
        if (typeof window !== "undefined") {
          const path = window.location.pathname;
          const isPublic = path === "/" || PUBLIC_NO_REDIRECT_PREFIXES.some((p) => path.startsWith(p));
          if (!isPublic) {
            const redirect = encodeURIComponent(
              `${window.location.pathname}${window.location.search}`,
            );
            window.location.href = `/login?redirect=${redirect}`;
          }
        }
        return false;
      })
      .finally(() => {
        refreshPromise = null;
      });
  }

  return refreshPromise;
}

async function handleResponse<T>(response: Response): Promise<T> {
  const data = await parseJsonSafe(response);
  if (!response.ok) {
    const err = (data as ApiErrorShape).error;
    const fallback =
      response.status === 503
        ? l3(
            "Serviço temporariamente indisponível. Tente novamente em instantes.",
            "Service temporarily unavailable. Please try again shortly.",
            "Service temporairement indisponible. Veuillez réessayer dans un instant.",
          )
        : response.status === 500
          ? l3(
              "Erro interno no servidor. Confirme o estado do backend.",
              "Internal server error. Please try again later.",
              "Erreur interne du serveur. Veuillez réessayer plus tard.",
            )
          : l3(`Erro HTTP ${response.status}`, `HTTP Error ${response.status}`, `Erreur HTTP ${response.status}`);
    const message = err?.message ?? err?.code ?? fallback;
    throw new ApiError(message, response.status, err?.details, err?.code, err?.email);
  }
  return data as T;
}

export async function apiRequest<T>(
  path: string,
  method: HttpMethod,
  body?: unknown,
  withAuth = true,
  retried = false,
): Promise<T> {
  let response: Response;
  try {
    response = await fetchWithTimeout(`${API_BASE_URL}${path}`, {
      method,
      credentials: path.startsWith("/auth/") ? "include" : undefined,
      headers: buildHeaders(withAuth, body ? "application/json" : undefined, path.startsWith("/auth/")),
      body: body ? JSON.stringify(body) : undefined,
      cache: "no-store",
    });
  } catch (error) {
    if (error instanceof ApiError) throw error;
    if (isTimeoutError(error)) {
      throw new ApiError(
        l3(
          "O servidor demorou demasiado a responder (timeout). Verifique a ligação e tente novamente.",
          "Server timed out. Check your connection and try again.",
          "Le serveur a mis trop de temps à répondre. Vérifiez votre connexion et réessayez.",
        ),
        408,
      );
    }
    throw error;
  }

  if (response.status === 401 && withAuth && !retried) {
    const refreshed = await tryRefreshToken();
    if (refreshed) return apiRequest<T>(path, method, body, withAuth, true);
  }

  return handleResponse<T>(response);
}

export async function apiUpload<T>(
  path: string,
  formData: FormData,
  method: "POST" | "PATCH" = "POST",
  retried = false,
): Promise<T> {
  const headers: HeadersInit = { "Accept-Language": activeLocale() };
  const accessToken = tokenStore.getAccessToken();
  if (accessToken) headers["Authorization"] = `Bearer ${accessToken}`;

  const response = await fetchWithTimeout(`${API_BASE_URL}${path}`, {
    method,
    headers,
    body: formData,
    cache: "no-store",
  });

  if (response.status === 401 && !retried) {
    const refreshed = await tryRefreshToken();
    if (refreshed) return apiUpload<T>(path, formData, method, true);
  }

  return handleResponse<T>(response);
}

export async function apiBlob(
  path: string,
  retried = false,
): Promise<{ blob: Blob; filename: string }> {
  const headers: HeadersInit = { "Accept-Language": activeLocale() };
  const accessToken = tokenStore.getAccessToken();
  if (accessToken) headers["Authorization"] = `Bearer ${accessToken}`;

  const response = await fetchWithTimeout(`${API_BASE_URL}${path}`, {
    method: "GET",
    headers,
    cache: "no-store",
  });

  if (response.status === 401 && !retried) {
    const refreshed = await tryRefreshToken();
    if (refreshed) return apiBlob(path, true);
  }

  if (!response.ok) {
    const data = await parseJsonSafe(response);
    const message =
      (data as ApiErrorShape).error?.message ??
      (data as ApiErrorShape).error?.code ??
      l3(`Erro HTTP ${response.status}`, `HTTP Error ${response.status}`, `Erreur HTTP ${response.status}`);
    throw new ApiError(message, response.status);
  }

  const disposition = response.headers.get("Content-Disposition") ?? "";
  const match = disposition.match(/filename="?([^"]+)"?/);
  const filename = match?.[1] ?? "download";

  return { blob: await response.blob(), filename };
}

export async function apiBlobPost(
  path: string,
  body?: unknown,
  retried = false,
): Promise<{ blob: Blob; filename: string }> {
  const headers: HeadersInit = {
    "Content-Type": "application/json",
    "Accept-Language": activeLocale(),
  };
  const accessToken = tokenStore.getAccessToken();
  if (accessToken) headers["Authorization"] = `Bearer ${accessToken}`;

  const response = await fetchWithTimeout(`${API_BASE_URL}${path}`, {
    method: "POST",
    headers,
    body: body !== undefined ? JSON.stringify(body) : undefined,
    cache: "no-store",
  });

  if (response.status === 401 && !retried) {
    const refreshed = await tryRefreshToken();
    if (refreshed) return apiBlobPost(path, body, true);
  }

  if (!response.ok) {
    const data = await parseJsonSafe(response);
    const message =
      (data as ApiErrorShape).error?.message ??
      (data as ApiErrorShape).error?.code ??
      l3(`Erro HTTP ${response.status}`, `HTTP Error ${response.status}`, `Erreur HTTP ${response.status}`);
    throw new ApiError(message, response.status);
  }

  const disposition = response.headers.get("Content-Disposition") ?? "";
  const match = disposition.match(/filename="?([^"]+)"?/);
  const filename = match?.[1] ?? "download.pdf";

  return { blob: await response.blob(), filename };
}

export function buildQuery(params: Record<string, string | number | boolean | undefined | null>) {
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null && value !== "") {
      search.set(key, String(value));
    }
  }
  const qs = search.toString();
  return qs ? `?${qs}` : "";
}
