"use client";

import { Suspense } from "react";

import { AuthShell } from "@/features/auth/components/auth-shell";
import { ResetPasswordForm } from "@/features/auth/components/reset-password-form";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";

function ResetPasswordFormFallback() {
  return <div className="h-48 animate-pulse rounded-xl bg-zinc-100" />;
}

export default function ResetPasswordPage() {
  const { locale } = useI18n();

  return (
    <AuthShell title={tri(locale, "Nova palavra-passe", "New password", "Nouveau mot de passe")}>
      <Suspense fallback={<ResetPasswordFormFallback />}>
        <ResetPasswordForm />
      </Suspense>
    </AuthShell>
  );
}
