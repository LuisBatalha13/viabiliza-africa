"use client";

import { useMemo, useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { zodResolver } from "@hookform/resolvers/zod";
import { toast } from "sonner";

import { useI18n } from "@/components/providers/locale-provider";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { Modal } from "@/components/ui/modal";
import { tri } from "@/i18n/tri";
import { ApiError } from "@/lib/api/http-client";
import { authApi } from "@/lib/api/auth-api";
import type { UserRole } from "@/lib/types/auth";

export function RegisterUserModal({
  open,
  onClose,
  onSuccess,
}: {
  open: boolean;
  onClose: () => void;
  onSuccess: () => void;
}) {
  const { locale } = useI18n();
  const [submitting, setSubmitting] = useState(false);

  const schema = useMemo(
    () =>
      z.object({
        email: z.email(tri(locale, "Email inválido", "Invalid email", "E-mail invalide")),
        password: z
          .string()
          .min(8, tri(locale, "Mínimo 8 caracteres", "Minimum 8 characters", "Minimum 8 caractères")),
        full_name: z
          .string()
          .min(2, tri(locale, "Mínimo 2 caracteres", "Minimum 2 characters", "Minimum 2 caractères")),
        role: z.enum(["financial", "user"]),
      }),
    [locale],
  );

  type FormValues = z.infer<typeof schema>;

  const form = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: { email: "", password: "", full_name: "", role: "financial" },
  });

  const onSubmit = form.handleSubmit(async (values) => {
    setSubmitting(true);
    try {
      await authApi.register({
        email: values.email,
        password: values.password,
        full_name: values.full_name,
        role: values.role as Exclude<UserRole, "admin">,
      });
      toast.success(tri(locale, "Utilizador registado", "User registered", "Utilisateur enregistré"));
      form.reset();
      onSuccess();
      onClose();
    } catch (error) {
      toast.error(
        error instanceof ApiError
          ? error.message
          : tri(locale, "Erro ao registar", "Registration error", "Erreur d'inscription"),
      );
    } finally {
      setSubmitting(false);
    }
  });

  return (
    <Modal open={open} onClose={onClose} title={tri(locale, "Registar utilizador", "Register user", "Créer un utilisateur")}>
      <form onSubmit={onSubmit} className="space-y-4">
        <Input label={tri(locale, "Nome completo", "Full name", "Nom complet")} {...form.register("full_name")} error={form.formState.errors.full_name?.message} />
        <Input label={tri(locale, "Email", "Email", "E-mail")} type="email" {...form.register("email")} error={form.formState.errors.email?.message} />
        <Input
          label={tri(locale, "Palavra-passe", "Password", "Mot de passe")}
          type="password"
          {...form.register("password")}
          error={form.formState.errors.password?.message}
        />
        <Select label={tri(locale, "Perfil", "Role", "Profil")} {...form.register("role")}>
          <option value="financial">{tri(locale, "Analista financeiro", "Financial analyst", "Analyste financier")}</option>
          <option value="user">{tri(locale, "Utilizador comum", "Standard user", "Utilisateur standard")}</option>
        </Select>
        <Button type="submit" loading={submitting} className="w-full">
          {tri(locale, "Registar", "Register", "Enregistrer")}
        </Button>
      </form>
    </Modal>
  );
}
