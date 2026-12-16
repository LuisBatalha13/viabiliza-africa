"use client";

import { useMemo, useState, useEffect } from "react";
import { useSearchParams } from "next/navigation";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { zodResolver } from "@hookform/resolvers/zod";
import { Eye, EyeOff, KeyRound, LockKeyhole, Mail, UserRound } from "lucide-react";
import { toast } from "sonner";

import {
  AuthField,
  AuthFormFooter,
  AuthSubmitButton,
} from "@/features/auth/components/auth-form-primitives";
import { AuthSocialSection } from "@/features/auth/components/google-auth-button";
import { AuthTermsCheckbox, useRegistrationConfig } from "@/features/auth/components/auth-terms-checkbox";
import { ApiError } from "@/lib/api/http-client";
import { sanitizeInternalRedirect } from "@/lib/auth/safe-redirect";
import { useAuth } from "@/components/providers/auth-provider";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";

type SignupFormValues = {
  email: string;
  full_name: string;
  password: string;
  confirm_password: string;
};

type OtpFormValues = { code: string };

export function SignupForm() {
  const { requestSignupOtp, verifySignupOtp, resendSignupOtp } = useAuth();
  const { t, locale } = useI18n();
  const t3 = (pt: string, en: string, fr: string) => tri(locale, pt, en, fr);
  const searchParams = useSearchParams();
  const redirectTo = sanitizeInternalRedirect(searchParams.get("redirect"));

  const [step, setStep] = useState<"details" | "otp">("details");
  const [email, setEmail] = useState("");
  const [devOtp, setDevOtp] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [resendCooldown, setResendCooldown] = useState(0);
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirm, setShowConfirm] = useState(false);
  const [termsAccepted, setTermsAccepted] = useState(false);
  const regConfig = useRegistrationConfig();

  useEffect(() => {
    if (resendCooldown <= 0) return;
    const timer = window.setTimeout(() => setResendCooldown((s) => s - 1), 1000);
    return () => window.clearTimeout(timer);
  }, [resendCooldown]);

  const signupSchema = useMemo(
    () =>
      z
        .object({
          email: z.email(t("auth.invalidEmail")),
          full_name: z.string().min(
            2,
            tri(locale, "Mínimo 2 caracteres", "At least 2 characters", "Minimum 2 caractères"),
          ),
          password: z.string().min(8, t("auth.signupPasswordHint")),
          confirm_password: z.string().min(8, t("auth.signupPasswordHint")),
        })
        .refine((data) => data.password === data.confirm_password, {
          message: t("auth.passwordsMismatch"),
          path: ["confirm_password"],
        }),
    [t],
  );

  const otpSchema = useMemo(
    () =>
      z.object({
        code: z
          .string()
          .length(6, t("auth.otpRequired"))
          .regex(/^\d{6}$/, t("auth.otpRequired")),
      }),
    [t],
  );

  const detailsForm = useForm<SignupFormValues>({
    resolver: zodResolver(signupSchema),
    defaultValues: { email: "", full_name: "", password: "", confirm_password: "" },
  });

  const otpForm = useForm<OtpFormValues>({
    resolver: zodResolver(otpSchema),
    defaultValues: { code: "" },
  });

  const onRequestOtp = detailsForm.handleSubmit(async (values) => {
    if (!termsAccepted) {
      toast.error(t("auth.termsRequired"));
      return;
    }
    setSubmitting(true);
    try {
      const result = await requestSignupOtp({
        email: values.email,
        password: values.password,
        full_name: values.full_name,
        terms_accepted: true,
        terms_version: regConfig?.terms_version,
      });
      setEmail(values.email.trim().toLowerCase());
      setStep("otp");
      setResendCooldown(60);
      toast.success(t("auth.signupOtpSent"));
      if (result.dev_otp) {
        setDevOtp(result.dev_otp);
        otpForm.setValue("code", result.dev_otp);
        toast.message(t("auth.signupDevOtp", { code: result.dev_otp }));
      }
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t("common.error"));
    } finally {
      setSubmitting(false);
    }
  });

  const onVerifyOtp = otpForm.handleSubmit(async (values) => {
    setSubmitting(true);
    try {
      await verifySignupOtp(email, values.code, redirectTo, {
        terms_accepted: true,
        terms_version: regConfig?.terms_version,
      });
      toast.success(t("auth.signupSuccess"));
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t("common.error"));
    } finally {
      setSubmitting(false);
    }
  });

  const handleResend = async () => {
    if (resendCooldown > 0) return;
    try {
      const result = await resendSignupOtp(email);
      setResendCooldown(60);
      toast.success(result.message);
      if (result.dev_otp) {
        setDevOtp(result.dev_otp);
        otpForm.setValue("code", result.dev_otp);
        toast.message(t("auth.signupDevOtp", { code: result.dev_otp }));
      }
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t("common.error"));
    }
  };

  const loginHref = redirectTo
    ? `/login?redirect=${encodeURIComponent(redirectTo)}`
    : "/login";

  if (step === "otp") {
    return (
      <form onSubmit={onVerifyOtp} className="space-y-4">
        {devOtp ? (
          <div className="rounded-xl border border-emerald-300 bg-emerald-50/90 p-4 text-emerald-950 shadow-sm">
            <div className="flex items-start justify-between gap-3">
              <div>
                <p className="text-xs font-bold uppercase tracking-wider text-emerald-800">
                  {t3("Código de Verificação Gerado", "Verification Code Generated", "Code de vérification généré")}
                </p>
                <div className="mt-1 flex items-center gap-2">
                  <span className="font-mono text-2xl font-black tracking-widest text-emerald-950 bg-white/95 px-3 py-1 rounded-md border border-emerald-200 shadow-xs inline-block">
                    {devOtp}
                  </span>
                </div>
                <p className="mt-2 text-xs text-emerald-700 leading-relaxed">
                  {t3(
                    "Servidor SMTP não configurado. O código foi gerado e pré-preenchido automaticamente para acesso imediato.",
                    "SMTP server not configured. The code was automatically generated and pre-filled for immediate access.",
                    "Serveur SMTP non configuré. Le code a été généré automatiquement pour un accès immédiat.",
                  )}
                </p>
              </div>
              <button
                type="button"
                onClick={() => otpForm.setValue("code", devOtp)}
                className="shrink-0 rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-700 transition"
              >
                {t3("Preencher", "Fill in", "Remplir")}
              </button>
            </div>
          </div>
        ) : (
          <p className="text-base leading-relaxed text-zinc-600 sm:text-[1.05rem]">
            {t("auth.signupVerifySubtitle", { email })}
          </p>
        )}

        <AuthField
          label="OTP"
          inputMode="numeric"
          autoComplete="one-time-code"
          maxLength={6}
          placeholder="000000"
          icon={<KeyRound className="h-5 w-5" strokeWidth={1.75} />}
          inputClassName="text-center text-lg tracking-[0.35em] font-semibold"
          error={otpForm.formState.errors.code?.message}
          {...otpForm.register("code")}
        />

        <AuthSubmitButton loading={submitting}>{t("auth.signupVerifyButton")}</AuthSubmitButton>

        <p className="text-center text-base text-zinc-500 sm:text-[1.05rem]">
          <button
            type="button"
            disabled={resendCooldown > 0}
            onClick={() => void handleResend()}
            className="font-semibold text-sky-600 hover:underline disabled:opacity-50"
          >
            {resendCooldown > 0
              ? t("auth.signupResendWait", { seconds: resendCooldown })
              : t("auth.signupResend")}
          </button>
        </p>

        <p className="text-center text-base text-zinc-500 sm:text-[1.05rem]">
          <button
            type="button"
            onClick={() => setStep("details")}
            className="font-medium text-zinc-600 hover:underline"
          >
            ← {t("common.cancel")}
          </button>
        </p>
      </form>
    );
  }

  return (
    <div className="space-y-4">
      <AuthTermsCheckbox checked={termsAccepted} onChange={setTermsAccepted} />

      <AuthSocialSection
        redirectTo={redirectTo}
        requireTerms
        termsAccepted={termsAccepted}
        termsVersion={regConfig?.terms_version}
      />

      <form onSubmit={onRequestOtp} className="space-y-4">
      <AuthField
        label={t3("Nome", "Name", "Nom complet")}
        type="text"
        autoComplete="name"
        placeholder={t3("Insira seu nome", "Enter your name", "Saisissez votre nom")}
        icon={<UserRound className="h-5 w-5" strokeWidth={1.75} />}
        error={detailsForm.formState.errors.full_name?.message}
        {...detailsForm.register("full_name")}
      />

      <AuthField
        label={t("common.email")}
        type="email"
        autoComplete="email"
        placeholder={t3("seu@email.com", "Enter your email", "votre@email.com")}
        icon={<Mail className="h-5 w-5" strokeWidth={1.75} />}
        error={detailsForm.formState.errors.email?.message}
        {...detailsForm.register("email")}
      />

      <AuthField
        label={t3("Senha", "Password", "Mot de passe")}
        type={showPassword ? "text" : "password"}
        autoComplete="new-password"
        placeholder={t3("Insira sua senha", "Enter your password", "Saisissez votre mot de passe")}
        icon={<LockKeyhole className="h-5 w-5" strokeWidth={1.75} />}
        error={detailsForm.formState.errors.password?.message}
        rightElement={
          <button
            type="button"
            onClick={() => setShowPassword((v) => !v)}
            className="text-zinc-400 transition hover:text-zinc-600"
            aria-label={showPassword ? t3("Ocultar senha", "Hide password", "Masquer le mot de passe") : t3("Mostrar senha", "Show password", "Afficher le mot de passe")}
          >
            {showPassword ? <EyeOff className="h-5 w-5" /> : <Eye className="h-5 w-5" />}
          </button>
        }
        {...detailsForm.register("password")}
      />

      <AuthField
        label={t3("Confirmar Senha", "Confirm password", "Confirmer le mot de passe")}
        type={showConfirm ? "text" : "password"}
        autoComplete="new-password"
        placeholder={t3("Confirme sua senha", "Repeat your password", "Confirmez votre mot de passe")}
        icon={<LockKeyhole className="h-5 w-5" strokeWidth={1.75} />}
        error={detailsForm.formState.errors.confirm_password?.message}
        rightElement={
          <button
            type="button"
            onClick={() => setShowConfirm((v) => !v)}
            className="text-zinc-400 transition hover:text-zinc-600"
            aria-label={showConfirm ? t3("Ocultar senha", "Hide password", "Masquer le mot de passe") : t3("Mostrar senha", "Show password", "Afficher le mot de passe")}
          >
            {showConfirm ? <EyeOff className="h-5 w-5" /> : <Eye className="h-5 w-5" />}
          </button>
        }
        {...detailsForm.register("confirm_password")}
      />

      <AuthSubmitButton loading={submitting}>
        {t3("Criar Conta", "Create account", "Créer un compte")}
      </AuthSubmitButton>

      <AuthFormFooter
        prompt={t3("Já tem uma conta?", "Already have an account?", "Vous avez déjà un compte ?")}
        linkHref={loginHref}
        linkLabel={t3("Entrar", "Sign in", "Se connecter")}
      />
      </form>
    </div>
  );
}
