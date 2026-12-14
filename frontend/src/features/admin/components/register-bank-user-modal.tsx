"use client";

import { useMemo, useState } from "react";
import { useForm, useWatch } from "react-hook-form";
import { z } from "zod";
import { zodResolver } from "@hookform/resolvers/zod";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Modal } from "@/components/ui/modal";
import { BankInstitutionSelect } from "@/features/financier/components/bank-institution-select";
import { ANGOLAN_BANK_CODES } from "@/lib/data/angolan-banks";
import { useI18n } from "@/components/providers/locale-provider";
import { tri } from "@/i18n/tri";
import { ApiError } from "@/lib/api/http-client";
import { authApi } from "@/lib/api/auth-api";

type FormValues = {
  email: string;
  password: string;
  full_name: string;
  bank_code: (typeof ANGOLAN_BANK_CODES)[number];
};

export function RegisterBankUserModal({
  open,
  onClose,
  onSuccess,
}: {
  open: boolean;
  onClose: () => void;
  onSuccess: () => void;
}) {
  const { t, locale } = useI18n();
  const [submitting, setSubmitting] = useState(false);

  const schema = useMemo(
    () =>
      z.object({
        email: z.email(tri(locale, "Email inválido", "Invalid email", "E-mail invalide")),
        password: z.string().min(8, tri(locale, "Mínimo 8 caracteres", "Minimum 8 characters", "Minimum 8 caractères")),
        full_name: z.string().min(2, tri(locale, "Mínimo 2 caracteres", "Minimum 2 characters", "Minimum 2 caractères")),
        bank_code: z.enum(ANGOLAN_BANK_CODES),
      }),
    [locale],
  );

  const form = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: { email: "", password: "", full_name: "", bank_code: "bfa" },
  });
  const selectedBankCode = useWatch({ control: form.control, name: "bank_code" });

  const onSubmit = form.handleSubmit(async (values) => {
    setSubmitting(true);
    try {
      await authApi.register({
        email: values.email,
        password: values.password,
        full_name: values.full_name,
        role: "bank",
        bank_code: values.bank_code,
      });
      toast.success(t("adminBank.createSuccess"));
      form.reset({ email: "", password: "", full_name: "", bank_code: values.bank_code });
      onSuccess();
      onClose();
    } catch (error) {
      toast.error(error instanceof ApiError ? error.message : t("common.error"));
    } finally {
      setSubmitting(false);
    }
  });

  return (
    <Modal open={open} onClose={onClose} title={t("adminBank.createAccess")} description={t("adminBank.createDesc")}>
      <form onSubmit={onSubmit} className="space-y-4">
        <BankInstitutionSelect
          label={t("adminBank.institution")}
          value={selectedBankCode}
          onChange={(code) => form.setValue("bank_code", code as FormValues["bank_code"], { shouldValidate: true })}
        />
        <Input
          label={t("adminBank.contactName")}
          {...form.register("full_name")}
          error={form.formState.errors.full_name?.message}
        />
        <Input
          label={t("common.email")}
          type="email"
          {...form.register("email")}
          error={form.formState.errors.email?.message}
        />
        <Input
          label={t("common.password")}
          type="password"
          {...form.register("password")}
          error={form.formState.errors.password?.message}
        />
        <Button type="submit" loading={submitting} className="w-full">
          {t("adminBank.createAccess")}
        </Button>
      </form>
    </Modal>
  );
}
