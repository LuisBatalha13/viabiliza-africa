import { NextResponse } from "next/server";
import type { NextRequest } from "next/server";
import { sanitizeInternalRedirect } from "@/lib/auth/safe-redirect";

const protectedPaths = [
  "/dashboard",
  "/admin",
  "/projects",
  "/conta",
  "/financiador",
  "/escritorio",
  "/importacoes",
  "/geo",
  "/connect",
  "/investcontrol",
  "/ipo",
  "/mercados",
  "/preferencias",
  "/academia",
];

const delegatedAdminPaths = ["/admin", "/admin/financas", "/admin/rh", "/admin/parcerias-agenda"];

interface AccessTokenClaims {
  sub?: string;
  role?: string;
  exp?: number;
  type?: string;
}

function base64UrlToBytes(input: string): Uint8Array {
  const padded = input.replace(/-/g, "+").replace(/_/g, "/") + "===".slice((input.length + 3) % 4);
  const binary = atob(padded);
  const bytes = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i++) {
    bytes[i] = binary.charCodeAt(i);
  }
  return bytes;
}

async function verifyAccessToken(token: string): Promise<AccessTokenClaims | null> {
  try {
    const parts = token.split(".");
    if (parts.length !== 3) return null;

    const [headerB64, payloadB64, sigB64] = parts;
    const secret = process.env.JWT_SECRET_KEY;

    if (secret && typeof crypto !== "undefined" && crypto.subtle) {
      const encoder = new TextEncoder();
      const key = await crypto.subtle.importKey(
        "raw",
        encoder.encode(secret),
        { name: "HMAC", hash: "SHA-256" },
        false,
        ["verify"],
      );
      const sigBytes = base64UrlToBytes(sigB64);
      const dataBytes = encoder.encode(`${headerB64}.${payloadB64}`);
      const valid = await crypto.subtle.verify(
        "HMAC",
        key,
        sigBytes.buffer as ArrayBuffer,
        dataBytes,
      );
      if (!valid) return null;
    }

    const payloadJson = new TextDecoder().decode(base64UrlToBytes(payloadB64));
    const claims = JSON.parse(payloadJson) as AccessTokenClaims;
    if (claims.type && claims.type !== "access") return null;
    if (typeof claims.exp === "number" && claims.exp * 1000 <= Date.now()) {
      return null;
    }
    return claims;
  } catch {
    return null;
  }
}

function redirectWithClearedSession(target: URL): NextResponse {
  const res = NextResponse.redirect(target);
  res.cookies.delete("va_access_token");
  res.cookies.delete("va_user_role");
  return res;
}

export async function proxy(request: NextRequest) {
  const pathname = request.nextUrl.pathname;
  const rawToken = request.cookies.get("va_access_token")?.value;
  const claims = rawToken ? await verifyAccessToken(rawToken) : null;
  const isAuthenticated = Boolean(claims?.sub);
  // Derivar role do JWT verificado (evita escalonamento manipulando cookie va_user_role)
  const role = claims?.role ?? null;

  const requiresAuth = protectedPaths.some((path) => pathname.startsWith(path));

  if (requiresAuth && !isAuthenticated) {
    const loginUrl = new URL("/login", request.url);
    loginUrl.searchParams.set("redirect", pathname);
    return rawToken ? redirectWithClearedSession(loginUrl) : NextResponse.redirect(loginUrl);
  }

  const isDelegatedCommandRoute = delegatedAdminPaths.some(
    (p) => pathname === p || (p !== "/admin" && pathname.startsWith(`${p}/`)),
  );
  if (pathname.startsWith("/admin") && role !== "admin" && !(isDelegatedCommandRoute && role !== "bank")) {
    return NextResponse.redirect(
      new URL(role === "bank" ? "/financiador" : "/dashboard", request.url),
    );
  }

  if (role === "bank" && isAuthenticated) {
    const allowed =
      pathname.startsWith("/financiador") ||
      pathname.startsWith("/importacoes") ||
      pathname === "/login" ||
      pathname.startsWith("/login");
    if (!allowed) {
      return NextResponse.redirect(new URL("/financiador", request.url));
    }
  }

  if ((pathname === "/login" || pathname === "/signup") && isAuthenticated) {
    const safeRedirect = sanitizeInternalRedirect(request.nextUrl.searchParams.get("redirect"));
    if (safeRedirect) {
      return NextResponse.redirect(new URL(safeRedirect, request.url));
    }
    const dest = role === "bank" ? "/financiador" : "/dashboard";
    return NextResponse.redirect(new URL(dest, request.url));
  }

  return NextResponse.next();
}

// Compatibilidade retroativa
export { proxy as middleware };
export default proxy;

export const config = {
  matcher: [
    "/login",
    "/signup",
    "/dashboard/:path*",
    "/admin",
    "/admin/:path*",
    "/projects/:path*",
    "/conta/:path*",
    "/financiador",
    "/financiador/:path*",
    "/escritorio",
    "/escritorio/:path*",
    "/importacoes",
    "/importacoes/:path*",
    "/geo",
    "/geo/:path*",
    "/connect",
    "/connect/:path*",
    "/investcontrol",
    "/investcontrol/:path*",
    "/ipo",
    "/ipo/:path*",
    "/mercados",
    "/mercados/:path*",
    "/preferencias",
    "/academia",
  ],
};
