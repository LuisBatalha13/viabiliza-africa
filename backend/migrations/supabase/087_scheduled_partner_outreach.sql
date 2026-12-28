-- ============================================================================
-- Migration 087: Envio Programável & Automático de Ofícios/Emails Institucionais
-- Estende public.partnership_outreach_logs com agendamento (scheduled_for),
-- nota personalizada, follow-up automático e cancelamento antes do disparo.
-- ============================================================================

ALTER TABLE public.partnership_outreach_logs
    ADD COLUMN IF NOT EXISTS scheduled_for       TIMESTAMPTZ NULL,
    ADD COLUMN IF NOT EXISTS custom_note         TEXT NULL,
    ADD COLUMN IF NOT EXISTS auto_followup_days  INT NULL,
    ADD COLUMN IF NOT EXISTS followup_sent_at    TIMESTAMPTZ NULL,
    ADD COLUMN IF NOT EXISTS sent_at             TIMESTAMPTZ NULL,
    ADD COLUMN IF NOT EXISTS cancelled_at        TIMESTAMPTZ NULL;

ALTER TABLE public.partnership_outreach_logs
    DROP CONSTRAINT IF EXISTS partnership_outreach_logs_status_check;

ALTER TABLE public.partnership_outreach_logs
    ADD CONSTRAINT partnership_outreach_logs_status_check
    CHECK (status IN ('generated', 'scheduled', 'sent', 'simulated', 'failed', 'cancelled'));

ALTER TABLE public.partnership_outreach_logs
    DROP CONSTRAINT IF EXISTS partnership_outreach_logs_auto_followup_days_check;

ALTER TABLE public.partnership_outreach_logs
    ADD CONSTRAINT partnership_outreach_logs_auto_followup_days_check
    CHECK (auto_followup_days IS NULL OR (auto_followup_days >= 1 AND auto_followup_days <= 60));

CREATE INDEX IF NOT EXISTS idx_partnership_outreach_scheduled_due
    ON public.partnership_outreach_logs(scheduled_for)
    WHERE status = 'scheduled';
