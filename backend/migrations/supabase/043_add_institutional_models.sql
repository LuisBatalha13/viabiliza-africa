-- Migration 043: Add 6 institutional feasibility models (World Bank, IFC, AfDB, ADB, UNIDO, MIT)
ALTER TABLE public.reports DROP CONSTRAINT IF EXISTS reports_report_type_check;
ALTER TABLE public.reports
    ADD CONSTRAINT reports_report_type_check
    CHECK (
        report_type IN (
            'international',
            'academic',
            'world_bank',
            'ifc',
            'afdb',
            'adb',
            'unido',
            'mit',
            'bfa',
            'bda',
            'fada'
        )
    );
