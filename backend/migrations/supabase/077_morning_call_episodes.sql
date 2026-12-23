-- Migration 077: Biblioteca de episódios do Viabiliza+Markets Morning Call Original
-- Append-only após 076. Executar manualmente no Supabase SQL Editor.

CREATE TABLE IF NOT EXISTS public.morning_call_episodes (
    id                  UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    episode_number      INTEGER NOT NULL UNIQUE CHECK (episode_number >= 1),
    title               VARCHAR(200) NOT NULL,
    summary             TEXT,
    air_date            DATE NOT NULL,
    duration_minutes    INTEGER CHECK (duration_minutes IS NULL OR (duration_minutes >= 1 AND duration_minutes <= 240)),
    youtube_video_id    VARCHAR(20) CHECK (youtube_video_id IS NULL OR youtube_video_id ~ '^[A-Za-z0-9_-]{6,20}$'),
    youtube_url         TEXT,
    linkedin_post_url   TEXT,
    facebook_post_url   TEXT,
    chapters            JSONB NOT NULL DEFAULT '["Bolsa (BODIVA)","Petróleo & Gás","Dívida Pública","Câmbio","Agenda","Nossa Leitura"]'::jsonb,
    status              VARCHAR(20) NOT NULL DEFAULT 'draft' CHECK (status IN ('draft', 'scheduled', 'live', 'published', 'archived')),
    created_by          UUID REFERENCES public.users(id) ON DELETE SET NULL,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_morning_call_episodes_published
    ON public.morning_call_episodes (status, air_date DESC, episode_number DESC);

-- Blindagem RLS estrita (leitura pública via backend service_role com filtro status IN ('published','live'))
ALTER TABLE public.morning_call_episodes ENABLE ROW LEVEL SECURITY;

REVOKE ALL ON TABLE public.morning_call_episodes FROM anon, authenticated;

DROP POLICY IF EXISTS "service_role_morning_call_episodes" ON public.morning_call_episodes;
CREATE POLICY "service_role_morning_call_episodes"
    ON public.morning_call_episodes
    FOR ALL
    TO service_role
    USING (true)
    WITH CHECK (true);
