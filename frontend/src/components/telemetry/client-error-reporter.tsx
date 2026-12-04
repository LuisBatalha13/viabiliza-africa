"use client";

import { useEffect, useRef } from "react";
import { usePathname } from "next/navigation";

import { tokenStore } from "@/lib/auth/token-store";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL?.trim() || "/api/v1";

export function ClientErrorReporter() {
  const pathname = usePathname();
  const lastSentRef = useRef<{ key: string; ts: number }>({ key: "", ts: 0 });

  useEffect(() => {
    function sendClientError(payload: {
      message: string;
      stack?: string;
      error_name?: string;
      code?: string;
    }) {
      const msg = (payload.message || "").trim();
      if (!msg) return;
      const now = Date.now();
      const dedupeKey = `${pathname}:${msg.slice(0, 120)}`;
      if (dedupeKey === lastSentRef.current.key && now - lastSentRef.current.ts < 8000) {
        return;
      }
      lastSentRef.current = { key: dedupeKey, ts: now };

      const headers: Record<string, string> = { "Content-Type": "application/json" };
      const token = tokenStore.getAccessToken();
      if (token) headers["Authorization"] = `Bearer ${token}`;

      void fetch(`${API_BASE_URL}/telemetry/client-error`, {
        method: "POST",
        headers,
        body: JSON.stringify({
          ...payload,
          page_path: pathname,
          http_status: 500,
        }),
        keepalive: true,
      }).catch(() => {
        /* silêncio absoluto na telemetria */
      });
    }

    function onWindowError(ev: ErrorEvent) {
      sendClientError({
        message: ev.message || "Uncaught UI error",
        stack: ev.error?.stack ? String(ev.error.stack) : undefined,
        error_name: ev.error?.name || "WindowError",
        code: "client_runtime_error",
      });
    }

    function onUnhandledRejection(ev: PromiseRejectionEvent) {
      const reason = ev.reason;
      const message =
        reason instanceof Error ? reason.message : typeof reason === "string" ? reason : "Unhandled promise rejection";
      // Ignora ApiError HTTP já registada pelo backend em error_handlers.py
      if (reason && typeof reason === "object" && "status" in reason && typeof (reason as { status: unknown }).status === "number") {
        return;
      }
      sendClientError({
        message,
        stack: reason instanceof Error ? reason.stack : undefined,
        error_name: reason instanceof Error ? reason.name : "UnhandledRejection",
        code: "client_promise_rejection",
      });
    }

    window.addEventListener("error", onWindowError);
    window.addEventListener("unhandledrejection", onUnhandledRejection);
    return () => {
      window.removeEventListener("error", onWindowError);
      window.removeEventListener("unhandledrejection", onUnhandledRejection);
    };
  }, [pathname]);

  return null;
}
