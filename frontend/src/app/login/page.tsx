"use client";

import { Suspense } from "react";
import { AuthShell } from "@/features/auth/components/auth-shell";
import { LoginForm } from "@/features/auth/components/login-form";
import { useI18n } from "@/components/providers/locale-provider";

import { tri } from "@/i18n/tri";

function LoginFormFallback() {
  return <div className="h-48 animate-pulse rounded-xl bg-zinc-100" />;
}

export default function LoginPage() {
  const { locale } = useI18n();

  return (
    <AuthShell title={tri(locale, "Entrar", "Sign in", "Connexion")}>
      <Suspense fallback={<LoginFormFallback />}>
        <LoginForm />
      </Suspense>
    </AuthShell>
  );
}
