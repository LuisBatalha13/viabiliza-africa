"use client";

import { useCallback, useState } from "react";

import { useI18n } from "@/components/providers/locale-provider";
import { Button } from "@/components/ui/button";
import { Modal } from "@/components/ui/modal";
import { tri } from "@/i18n/tri";

export interface ConfirmOptions {
  title?: string;
  message: string;
  confirmLabel?: string;
  cancelLabel?: string;
  danger?: boolean;
}

export function ConfirmModal({
  open,
  title,
  message,
  confirmLabel,
  cancelLabel,
  danger = true,
  onConfirm,
  onCancel,
}: ConfirmOptions & {
  open: boolean;
  onConfirm: () => void;
  onCancel: () => void;
}) {
  const { locale } = useI18n();
  return (
    <Modal
      open={open}
      onClose={onCancel}
      size="sm"
      title={title ?? tri(locale, "Confirmar acção", "Confirm action", "Confirmer l'action")}
      footer={
        <div className="flex items-center justify-end gap-2">
          <Button variant="secondary" size="sm" onClick={onCancel}>
            {cancelLabel ?? tri(locale, "Cancelar", "Cancel", "Annuler")}
          </Button>
          <Button
            variant={danger ? "danger" : "primary"}
            size="sm"
            onClick={onConfirm}
          >
            {confirmLabel ?? tri(locale, "Confirmar", "Confirm", "Confirmer")}
          </Button>
        </div>
      }
    >
      <p className="text-sm leading-relaxed text-[var(--foreground)]">{message}</p>
    </Modal>
  );
}

type PendingConfirm = ConfirmOptions & {
  resolve: (confirmed: boolean) => void;
};

export function useConfirmDialog() {
  const [pending, setPending] = useState<PendingConfirm | null>(null);

  const confirmAction = useCallback((opts: string | ConfirmOptions): Promise<boolean> => {
    const normalized: ConfirmOptions = typeof opts === "string" ? { message: opts } : opts;
    return new Promise<boolean>((resolve) => {
      setPending({ ...normalized, resolve });
    });
  }, []);

  const handleClose = useCallback(() => {
    setPending((prev) => {
      prev?.resolve(false);
      return null;
    });
  }, []);

  const handleConfirm = useCallback(() => {
    setPending((prev) => {
      prev?.resolve(true);
      return null;
    });
  }, []);

  const confirmModalElement = (
    <ConfirmModal
      open={pending !== null}
      title={pending?.title}
      message={pending?.message ?? ""}
      confirmLabel={pending?.confirmLabel}
      cancelLabel={pending?.cancelLabel}
      danger={pending?.danger ?? true}
      onConfirm={handleConfirm}
      onCancel={handleClose}
    />
  );

  return { confirmAction, confirmModalElement };
}
