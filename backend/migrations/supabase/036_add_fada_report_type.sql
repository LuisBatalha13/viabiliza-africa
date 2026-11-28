-- Migration 036: Add FADA to report_type check constraint
ALTER TABLE public.reports DROP CONSTRAINT IF EXISTS reports_report_type_check;
ALTER TABLE public.reports ADD CONSTRAINT reports_report_type_check CHECK (report_type IN ('international', 'bfa', 'bda', 'fada'));
