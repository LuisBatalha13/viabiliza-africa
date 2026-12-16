/**
 * Sanitizes client-side `?redirect=` destinations to strictly prevent CWE-601 (Open Redirect).
 * Only relative internal application paths starting with a single `/` are accepted.
 */
const CONTROL_CHARS_RE = /[\u0000-\u001F\u007F]/;
const PROTOCOL_PREFIX_RE = /^[a-zA-Z][a-zA-Z0-9+.-]*:/;
const DUMMY_ORIGIN = "https://viabiliza.internal";

export function sanitizeInternalRedirect(raw?: string | null): string | undefined {
  if (!raw || typeof raw !== "string") return undefined;

  const trimmed = raw.trim();
  if (!trimmed || CONTROL_CHARS_RE.test(trimmed)) return undefined;

  // Iteratively check decoded forms to block encoded bypasses like /%2f%2fevil.com or /%5cevil.com
  let check = trimmed;
  for (let i = 0; i < 2; i += 1) {
    if (check.includes("\\") || check.startsWith("//") || PROTOCOL_PREFIX_RE.test(check)) {
      return undefined;
    }
    try {
      const next = decodeURIComponent(check);
      if (next === check) break;
      check = next;
    } catch {
      return undefined;
    }
  }

  if (!trimmed.startsWith("/") || trimmed.startsWith("//") || trimmed.includes("\\")) {
    return undefined;
  }

  try {
    const parsed = new URL(trimmed, DUMMY_ORIGIN);
    if (parsed.origin !== DUMMY_ORIGIN) return undefined;
    if (!parsed.pathname.startsWith("/") || parsed.pathname.startsWith("//")) return undefined;
    return `${parsed.pathname}${parsed.search}${parsed.hash}`;
  } catch {
    return undefined;
  }
}
