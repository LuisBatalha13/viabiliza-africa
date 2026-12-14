"use client";

import { AuthShell } from "@/features/auth/components/auth-shell";
import { RecoverPasswordForm } from "@/features/auth/components/recover-password-form";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";

export default function RecoverPasswordPage() {
  const { locale } = useI18n();

  return (
    <AuthShell title={tri(locale, "Recuperar palavra-passe", "Recover password", "Récupérer le mot de passe")}>
      <RecoverPasswordForm />
    </AuthShell>
  );
}
