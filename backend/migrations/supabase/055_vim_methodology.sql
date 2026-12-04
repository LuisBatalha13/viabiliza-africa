-- Migration 055: VIM® (Viabiliza Investment Methodology) & VIRI® Integration
-- Extends existing public.projects table cleanly without duplicating tables.

ALTER TABLE public.projects
    ADD COLUMN IF NOT EXISTS vim_stage VARCHAR(32) NOT NULL DEFAULT 'analisar',
    ADD COLUMN IF NOT EXISTS study_tier VARCHAR(32) NOT NULL DEFAULT 'full_feasibility',
    ADD COLUMN IF NOT EXISTS project_mode VARCHAR(32) NOT NULL DEFAULT 'greenfield',
    ADD COLUMN IF NOT EXISTS opportunity_profile JSONB NOT NULL DEFAULT '{}'::jsonb,
    ADD COLUMN IF NOT EXISTS viri_assessment JSONB NOT NULL DEFAULT '{}'::jsonb;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint WHERE conname = 'projects_vim_stage_check'
    ) THEN
        ALTER TABLE public.projects
            ADD CONSTRAINT projects_vim_stage_check
            CHECK (vim_stage IN (
                'idear', 'analisar', 'validar', 'estruturar',
                'financiar', 'implementar', 'monitorizar'
            ));
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint WHERE conname = 'projects_study_tier_check'
    ) THEN
        ALTER TABLE public.projects
            ADD CONSTRAINT projects_study_tier_check
            CHECK (study_tier IN (
                'opportunity', 'pre_feasibility', 'full_feasibility', 'bankable_appraisal'
            ));
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint WHERE conname = 'projects_project_mode_check'
    ) THEN
        ALTER TABLE public.projects
            ADD CONSTRAINT projects_project_mode_check
            CHECK (project_mode IN ('greenfield', 'expansion_modernization'));
    END IF;
END $$;

CREATE INDEX IF NOT EXISTS idx_projects_vim_classification
    ON public.projects (vim_stage, study_tier, project_mode)
    WHERE deleted_at IS NULL;
