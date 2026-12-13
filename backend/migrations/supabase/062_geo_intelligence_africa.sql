-- Migration 062: ViabilizA+ Pan-African Geo-Intelligence, Real Site Telemetry & Corridors

-- 1. Persistir telemetria geoespacial real por projecto (Mercado, Energia, Água, Estrada, Porto, Corredor)
ALTER TABLE public.projects
    ADD COLUMN IF NOT EXISTS geo_telemetry JSONB NOT NULL DEFAULT '{}'::jsonb;

-- 2. Índice composto para consultas espaciais rápidas por país e coordenadas (Clusters / Raios 25-150km)
CREATE INDEX IF NOT EXISTS idx_projects_geo_spatial
    ON public.projects (country, company_latitude, company_longitude)
    WHERE deleted_at IS NULL AND company_latitude IS NOT NULL AND company_longitude IS NOT NULL;
