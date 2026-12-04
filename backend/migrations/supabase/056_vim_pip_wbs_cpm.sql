-- Migration 056: Sprint VIM-3 — PIP (WBS, CPM/PERT & Matriz RACI) sobre public.kanban_tasks
-- Estende public.kanban_tasks sem duplicar tabelas de gestão de tarefas/dependências.

ALTER TABLE public.kanban_tasks
    ADD COLUMN IF NOT EXISTS wbs_code VARCHAR(32),
    ADD COLUMN IF NOT EXISTS duration_days NUMERIC(8, 2) NOT NULL DEFAULT 14,
    ADD COLUMN IF NOT EXISTS optimistic_days NUMERIC(8, 2),
    ADD COLUMN IF NOT EXISTS most_likely_days NUMERIC(8, 2),
    ADD COLUMN IF NOT EXISTS pessimistic_days NUMERIC(8, 2),
    ADD COLUMN IF NOT EXISTS raci_responsible VARCHAR(160),
    ADD COLUMN IF NOT EXISTS raci_accountable VARCHAR(160),
    ADD COLUMN IF NOT EXISTS raci_consulted VARCHAR(160),
    ADD COLUMN IF NOT EXISTS raci_informed VARCHAR(160),
    ADD COLUMN IF NOT EXISTS phase_gate VARCHAR(40) NOT NULL DEFAULT 'execution',
    ADD COLUMN IF NOT EXISTS budget_allocation NUMERIC(18, 2) NOT NULL DEFAULT 0;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint WHERE conname = 'kanban_tasks_phase_gate_check'
    ) THEN
        ALTER TABLE public.kanban_tasks
            ADD CONSTRAINT kanban_tasks_phase_gate_check
            CHECK (phase_gate IN ('conceptual_pip', 'detailed_pip', 'execution', 'commissioning'));
    END IF;
END $$;

CREATE INDEX IF NOT EXISTS idx_kanban_tasks_wbs_order
    ON public.kanban_tasks (project_id, wbs_code, position);
