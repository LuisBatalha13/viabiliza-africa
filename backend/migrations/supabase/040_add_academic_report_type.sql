-- Migration 040: Add ACADEMIC ('academic') report type for Universities & Professors
ALTER TABLE public.reports DROP CONSTRAINT IF EXISTS reports_report_type_check;
ALTER TABLE public.reports
    ADD CONSTRAINT reports_report_type_check
    CHECK (report_type IN ('international', 'academic', 'bfa', 'bda', 'fada'));
