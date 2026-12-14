"use client";

import { useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { zodResolver } from "@hookform/resolvers/zod";
import { Eye, EyeOff, LockKeyhole } from "lucide-react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { toast } from "sonner";

import {
  AuthField,
  AuthFormFooter,
  AuthSubmitButton,
} from "@/features/auth/components/auth-form-primitives";
import { ApiError } from "@/lib/api/http-client";
import { authApi } from "@/lib/api/auth-api";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";

export function ResetPasswordForm() {
  const { locale } = useI18n();
  const t3 = (pt: string, en: string, fr: string) => tri(locale, pt, en, fr);
  const router = useRouter();
  const searchParams = useSearchParams();
  const token = searchParams.get("token") ?? "";
  const [submitting, setSubmitting] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirm, setShowConfirm] = useState(false);

  const schema = z
    .object({
      new_password: z.string().min(8, t3("Mínimo de 8 caracteres", "Minimum 8 characters", "Minimum 8 caractères")),
      confirm_password: z
        .string()
        .min(8, t3("Confirme a palavra-passe", "Confirm your password", "Confirmez le mot de passe")),
    })
    .refine((data) => data.new_password === data.confirm_password, {
      message: t3("As palavras-passe não coincidem", "Passwords do not match", "Les mots de passe ne correspondent pas"),
      path: ["confirm_password"],
    });

  type FormValues = z.infer<typeof schema>;

  const form = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: { new_password: "", confirm_password: "" },
  });

  const onSubmit = form.handleSubmit(async (values) => {
    if (!token) {
      toast.error(
        t3(
          "Link inválido ou expirado. Solicite uma nova recuperação.",
          "Invalid or expired link. Request a new recovery email.",
          "Lien invalide ou expiré. Demandez une nouvelle récupération.",
        ),
      );
      return;
    }

    setSubmitting(true);
    try {
      await authApi.resetPassword(token, values.new_password);
      toast.success(
        t3("Palavra-passe redefinida com sucesso", "Password reset successfully", "Mot de passe réinitialisé avec succès"),
      );
      router.push("/login");
    } catch (error) {
      toast.error(
        error instanceof ApiError
          ? error.message
          : t3("Erro ao redefinir palavra-passe", "Failed to reset password", "Échec de la réinitialisation"),
      );
    } finally {
      setSubmitting(false);
    }
  });

  if (!token) {
    return (
      <div className="space-y-5 text-center">
        <p className="text-base leading-relaxed text-zinc-600 sm:text-[1.05rem]">
          {t3(
            "O link de recuperação é inválido ou expirou. Solicite um novo email de recuperação.",
            "The recovery link is invalid or expired. Request a new recovery email.",
            "Le lien de récupération est invalide ou expiré. Demandez un nouvel e-mail.",
          )}
        </p>
        <Link href="/recover-password" className="inline-flex text-base font-semibold text-sky-600 hover:underline sm:text-[1.05rem]">
          {t3("Solicitar nova recuperação", "Request new recovery", "Demander un nouveau lien")}
        </Link>
      </div>
    );
  }

  return (
    <form onSubmit={onSubmit} className="space-y-4">
      <AuthField
        label={t3("Nova senha", "New password", "Nouveau mot de passe")}
        type={showPassword ? "text" : "password"}
        autoComplete="new-password"
        placeholder={t3("Mínimo 8 caracteres", "Minimum 8 characters", "Minimum 8 caractères")}
        icon={<LockKeyhole className="h-5 w-5" strokeWidth={1.75} />}
        error={form.formState.errors.new_password?.message}
        rightElement={
          <button
            type="button"
            onClick={() => setShowPassword((v) => !v)}
            className="text-zinc-400 transition hover:text-zinc-600"
          >
            {showPassword ? <EyeOff className="h-5 w-5" /> : <Eye className="h-5 w-5" />}
          </button>
        }
        {...form.register("new_password")}
      />

      <AuthField
        label={t3("Confirmar Senha", "Confirm password", "Confirmer le mot de passe")}
        type={showConfirm ? "text" : "password"}
        autoComplete="new-password"
        placeholder={t3("Repita a palavra-passe", "Repeat your password", "Répétez le mot de passe")}
        icon={<LockKeyhole className="h-5 w-5" strokeWidth={1.75} />}
        error={form.formState.errors.confirm_password?.message}
        rightElement={
          <button
            type="button"
            onClick={() => setShowConfirm((v) => !v)}
            className="text-zinc-400 transition hover:text-zinc-600"
          >
            {showConfirm ? <EyeOff className="h-5 w-5" /> : <Eye className="h-5 w-5" />}
          </button>
        }
        {...form.register("confirm_password")}
      />

      <AuthSubmitButton loading={submitting}>
        {t3("Redefinir palavra-passe", "Reset password", "Réinitialiser le mot de passe")}
      </AuthSubmitButton>

      <AuthFormFooter
        linkHref="/login"
        linkLabel={t3("Voltar ao login", "Back to sign in", "Retour à la connexion")}
      />
    </form>
  );
}
