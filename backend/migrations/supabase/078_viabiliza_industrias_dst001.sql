-- Migration 078: Viabiliza+Indústrias — Índice de Produção Industrial (DST 001/2026)
-- Append-only após 077_morning_call_episodes.sql. Executar manualmente no Supabase SQL Editor.
-- Metodologia v1.0 | Base: Janeiro 2027 = 100 | Pesos: Primário 0.45 | Secundário 0.30 | Terciário 0.25
-- Conformidade: VFTA-DQ-001 (D1-D6, sandbox isolado) e Lei n.º 22/11 APD Angola (cofre PII + k >= 5).

-- Função reutilizável de imutabilidade (append-only real no PostgreSQL)
CREATE OR REPLACE FUNCTION public.ind_prevent_mutation()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    RAISE EXCEPTION 'Tabela % é imutável (append-only, DST 001/2026). Operação % bloqueada.', TG_TABLE_NAME, TG_OP;
END;
$$;

-- 1. Lotes de ingestão (Excel .xlsx / Sandbox / API automática)
CREATE TABLE IF NOT EXISTS public.ind_ingestion_batches (
    batch_id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    dataset_env             VARCHAR(16) NOT NULL DEFAULT 'sandbox'
                            CHECK (dataset_env IN ('sandbox', 'production')),
    source_channel          VARCHAR(32) NOT NULL
                            CHECK (source_channel IN ('excel_upload', 'sandbox_sim', 'company_form', 'erp_webhook', 'manual_ine')),
    file_name               VARCHAR(255),
    sha256_hash             CHAR(64) NOT NULL,
    quality_class           CHAR(2) NOT NULL DEFAULT 'D6'
                            CHECK (quality_class IN ('D1', 'D2', 'D3', 'D4', 'D5', 'D6')),
    status                  VARCHAR(24) NOT NULL DEFAULT 'dry_run'
                            CHECK (status IN ('dry_run', 'committed', 'quarantined', 'rejected')),
    rows_total              INTEGER NOT NULL DEFAULT 0 CHECK (rows_total >= 0),
    rows_valid              INTEGER NOT NULL DEFAULT 0 CHECK (rows_valid >= 0),
    rows_warning            INTEGER NOT NULL DEFAULT 0 CHECK (rows_warning >= 0),
    rows_error              INTEGER NOT NULL DEFAULT 0 CHECK (rows_error >= 0),
    summary_json            JSONB NOT NULL DEFAULT '{}'::jsonb,
    uploaded_by             UUID REFERENCES public.users(id) ON DELETE SET NULL,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_ind_batches_env_created
    ON public.ind_ingestion_batches (dataset_env, created_at DESC);

-- 2. A_EMPRESAS — Cadastro analítico (APENAS código; zero nomes reais)
CREATE TABLE IF NOT EXISTS public.ind_empresas (
    id_empresa              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    dataset_env             VARCHAR(16) NOT NULL DEFAULT 'production'
                            CHECK (dataset_env IN ('sandbox', 'production')),
    codigo_externo          VARCHAR(40) NOT NULL,
    sector                  VARCHAR(20) NOT NULL
                            CHECK (sector IN ('primario', 'secundario', 'terciario')),
    subsector_cae           VARCHAR(24) NOT NULL,
    provincia               VARCHAR(64) NOT NULL,
    peso_intra_sector       NUMERIC(12, 8) NOT NULL CHECK (peso_intra_sector > 0 AND peso_intra_sector <= 1),
    data_entrada            DATE NOT NULL,
    data_saida              DATE,
    estado                  VARCHAR(20) NOT NULL DEFAULT 'activa'
                            CHECK (estado IN ('activa', 'reserva', 'substituida')),
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (dataset_env, codigo_externo),
    CHECK (data_saida IS NULL OR data_saida >= data_entrada)
);

-- 3. Cofre PII separado (acesso restrito ao Responsável Técnico; programador não acede sem autorização)
CREATE TABLE IF NOT EXISTS public.ind_empresas_pii_vault (
    id_empresa              UUID PRIMARY KEY REFERENCES public.ind_empresas(id_empresa) ON DELETE CASCADE,
    nome_legal              VARCHAR(240) NOT NULL,
    nif_hash                CHAR(64),
    contacto_email          VARCHAR(200),
    consent_granted         BOOLEAN NOT NULL DEFAULT FALSE,
    consent_at              TIMESTAMPTZ,
    updated_by              UUID REFERENCES public.users(id) ON DELETE SET NULL,
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 4. B_DADOS_BRUTOS — INSERT ONLY (nunca UPDATE, nunca DELETE)
CREATE TABLE IF NOT EXISTS public.ind_dados_brutos (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    dataset_env             VARCHAR(16) NOT NULL DEFAULT 'sandbox'
                            CHECK (dataset_env IN ('sandbox', 'production')),
    batch_id                UUID REFERENCES public.ind_ingestion_batches(batch_id) ON DELETE RESTRICT,
    data_referencia         DATE NOT NULL,
    id_empresa              UUID NOT NULL REFERENCES public.ind_empresas(id_empresa) ON DELETE RESTRICT,
    tipo_registo            VARCHAR(16) NOT NULL DEFAULT 'original'
                            CHECK (tipo_registo IN ('original', 'correccao')),
    replaces_id             UUID REFERENCES public.ind_dados_brutos(id) ON DELETE RESTRICT,
    producao_qtd            NUMERIC(20, 4) CHECK (producao_qtd IS NULL OR producao_qtd >= 0),
    unidade                 VARCHAR(40) NOT NULL DEFAULT 'unit',
    var_diaria_pct          NUMERIC(14, 6),
    vendas_valor            NUMERIC(22, 4) CHECK (vendas_valor IS NULL OR vendas_valor >= 0),
    capacidade_pct          NUMERIC(8, 4) CHECK (capacidade_pct IS NULL OR (capacidade_pct >= 0 AND capacidade_pct <= 150)),
    paragem_sim_nao         BOOLEAN NOT NULL DEFAULT FALSE,
    motivo_paragem          VARCHAR(32)
                            CHECK (motivo_paragem IS NULL OR motivo_paragem IN ('energia', 'materia_prima', 'transporte', 'manutencao', 'outro')),
    quality_class           CHAR(2) NOT NULL DEFAULT 'D6'
                            CHECK (quality_class IN ('D1', 'D2', 'D3', 'D4', 'D5', 'D6')),
    hora_rececao            TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    ip_origem_hash          CHAR(64),
    CHECK (tipo_registo = 'original' OR replaces_id IS NOT NULL)
);

CREATE INDEX IF NOT EXISTS idx_ind_brutos_lookup
    ON public.ind_dados_brutos (dataset_env, data_referencia, id_empresa, hora_rececao DESC);

DROP TRIGGER IF EXISTS trg_ind_dados_brutos_immutable ON public.ind_dados_brutos;
CREATE TRIGGER trg_ind_dados_brutos_immutable
    BEFORE UPDATE OR DELETE ON public.ind_dados_brutos
    FOR EACH ROW EXECUTE FUNCTION public.ind_prevent_mutation();

-- 5. C_DADOS_VALIDADOS — Única tabela lida pelo motor de cálculo
CREATE TABLE IF NOT EXISTS public.ind_dados_validados (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    dataset_env             VARCHAR(16) NOT NULL DEFAULT 'sandbox'
                            CHECK (dataset_env IN ('sandbox', 'production')),
    data_referencia         DATE NOT NULL,
    id_empresa              UUID NOT NULL REFERENCES public.ind_empresas(id_empresa) ON DELETE RESTRICT,
    raw_id                  UUID REFERENCES public.ind_dados_brutos(id) ON DELETE RESTRICT,
    vintage                 VARCHAR(24) NOT NULL DEFAULT 'provisorio'
                            CHECK (vintage IN ('provisorio', 'semanal_definitivo', 'mensal_fechado')),
    var_validada_pct        NUMERIC(14, 6),
    capacidade_validada     NUMERIC(8, 4),
    incluida_indice         BOOLEAN NOT NULL,
    semaforo                VARCHAR(12) NOT NULL DEFAULT 'verde'
                            CHECK (semaforo IN ('verde', 'amarelo', 'vermelho')),
    flags_json              JSONB NOT NULL DEFAULT '[]'::jsonb,
    motivo_exclusao         TEXT,
    validado_por            UUID REFERENCES public.users(id) ON DELETE SET NULL,
    data_hora_validacao     TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (dataset_env, data_referencia, id_empresa, vintage)
);

CREATE INDEX IF NOT EXISTS idx_ind_validados_lookup
    ON public.ind_dados_validados (dataset_env, data_referencia, vintage);

-- 6. D_SERIES_TEMPORAIS — Uma linha por dia por vintage (nunca sobrescrever vintage anterior)
CREATE TABLE IF NOT EXISTS public.ind_series_temporais (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    dataset_env             VARCHAR(16) NOT NULL DEFAULT 'sandbox'
                            CHECK (dataset_env IN ('sandbox', 'production')),
    data                    DATE NOT NULL,
    vintage                 VARCHAR(24) NOT NULL
                            CHECK (vintage IN ('provisorio', 'semanal_definitivo', 'mensal_fechado')),
    base_label              VARCHAR(16) NOT NULL DEFAULT '2027-01',
    methodology_version     VARCHAR(16) NOT NULL DEFAULT '1.0.0',
    dataset_version         VARCHAR(40) NOT NULL DEFAULT 'dst001-v1',
    quality_class           CHAR(2) NOT NULL DEFAULT 'D5'
                            CHECK (quality_class IN ('D1', 'D2', 'D3', 'D4', 'D5', 'D6')),
    indice_geral            NUMERIC(20, 6),
    indice_primario         NUMERIC(20, 6),
    indice_secundario       NUMERIC(20, 6),
    indice_terciario        NUMERIC(20, 6),
    var_diaria_pct          NUMERIC(14, 6),
    var_semanal_pct         NUMERIC(14, 6),
    var_mensal_pct          NUMERIC(14, 6),
    var_homologa_pct        NUMERIC(14, 6),
    capacidade_media        NUMERIC(8, 4),
    n_empresas_respondentes INTEGER NOT NULL DEFAULT 0,
    n_empresas_activas      INTEGER NOT NULL DEFAULT 0,
    taxa_resposta           NUMERIC(8, 4),
    suprimido_k5            BOOLEAN NOT NULL DEFAULT FALSE,
    hash_snapshot           CHAR(64) NOT NULL,
    data_publicacao         TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (dataset_env, data, vintage, methodology_version)
);

CREATE INDEX IF NOT EXISTS idx_ind_series_lookup
    ON public.ind_series_temporais (dataset_env, vintage, data DESC);

DROP TRIGGER IF EXISTS trg_ind_series_immutable ON public.ind_series_temporais;
CREATE TRIGGER trg_ind_series_immutable
    BEFORE UPDATE OR DELETE ON public.ind_series_temporais
    FOR EACH ROW EXECUTE FUNCTION public.ind_prevent_mutation();

-- 7. E_COMPARACAO_OFICIAL — Reconciliação mensal vs INE
CREATE TABLE IF NOT EXISTS public.ind_comparacao_oficial (
    mes_referencia          DATE PRIMARY KEY,
    indice_viabiliza_mensal NUMERIC(20, 6),
    ipi_ine_primeira_pub    NUMERIC(20, 6),
    ipi_ine_revisto         NUMERIC(20, 6),
    diferenca_pontos        NUMERIC(20, 6),
    data_publicacao_ine     DATE,
    source_reference        TEXT,
    updated_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 8. F_PREVISOES_VINTAGE — Fase 2 (reservada; imutável após emissão)
CREATE TABLE IF NOT EXISTS public.ind_previsoes_vintage (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    dataset_env             VARCHAR(16) NOT NULL DEFAULT 'sandbox'
                            CHECK (dataset_env IN ('sandbox', 'production')),
    data_emissao_previsao   DATE NOT NULL,
    data_alvo               DATE NOT NULL,
    sector                  VARCHAR(20) NOT NULL
                            CHECK (sector IN ('geral', 'primario', 'secundario', 'terciario')),
    valor_previsto_central  NUMERIC(20, 6) NOT NULL,
    limite_inferior_80      NUMERIC(20, 6) NOT NULL,
    limite_superior_80      NUMERIC(20, 6) NOT NULL,
    modelo_utilizado        VARCHAR(64) NOT NULL,
    versao_modelo           VARCHAR(24) NOT NULL,
    valor_real_posterior    NUMERIC(20, 6),
    desvio_absoluto         NUMERIC(20, 6),
    desvio_pct              NUMERIC(14, 6),
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (dataset_env, data_emissao_previsao, data_alvo, sector, versao_modelo)
);

DROP TRIGGER IF EXISTS trg_ind_previsoes_immutable ON public.ind_previsoes_vintage;
CREATE TRIGGER trg_ind_previsoes_immutable
    BEFORE UPDATE OR DELETE ON public.ind_previsoes_vintage
    FOR EACH ROW EXECUTE FUNCTION public.ind_prevent_mutation();

-- 9. Log de auditoria imutável (quem validou, excluiu, fechou dia, quando, porquê)
CREATE TABLE IF NOT EXISTS public.ind_audit_log (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    dataset_env             VARCHAR(16) NOT NULL DEFAULT 'production'
                            CHECK (dataset_env IN ('sandbox', 'production')),
    actor_user_id           UUID REFERENCES public.users(id) ON DELETE SET NULL,
    action                  VARCHAR(64) NOT NULL,
    target_table            VARCHAR(64) NOT NULL,
    target_id               TEXT,
    reason                  TEXT,
    metadata_json           JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at              TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

DROP TRIGGER IF EXISTS trg_ind_audit_immutable ON public.ind_audit_log;
CREATE TRIGGER trg_ind_audit_immutable
    BEFORE UPDATE OR DELETE ON public.ind_audit_log
    FOR EACH ROW EXECUTE FUNCTION public.ind_prevent_mutation();

-- 10. Blindagem RLS estrita + REVOKE total de anon/authenticated (padrão 076/077)
DO $$
DECLARE
    t TEXT;
BEGIN
    FOREACH t IN ARRAY ARRAY[
        'ind_ingestion_batches',
        'ind_empresas',
        'ind_empresas_pii_vault',
        'ind_dados_brutos',
        'ind_dados_validados',
        'ind_series_temporais',
        'ind_comparacao_oficial',
        'ind_previsoes_vintage',
        'ind_audit_log'
    ]
    LOOP
        EXECUTE format('ALTER TABLE public.%I ENABLE ROW LEVEL SECURITY;', t);
        EXECUTE format('REVOKE ALL ON TABLE public.%I FROM anon, authenticated;', t);
        EXECUTE format('DROP POLICY IF EXISTS "service_role_%s" ON public.%I;', t, t);
        EXECUTE format(
            'CREATE POLICY "service_role_%s" ON public.%I FOR ALL TO service_role USING (true) WITH CHECK (true);',
            t, t
        );
    END LOOP;
END;
$$;

-- 11. Registo formal das fontes no catálogo VFTA (072 data_sources)
INSERT INTO public.data_sources (
    source_id, source_name, country, source_type, collection_method,
    update_frequency, licence_status, redistribution_allowed, validation_status
)
VALUES
    ('VIABILIZA_INDUSTRIAS_DST001', 'Viabiliza+Indústrias — Painel DST 001/2026', 'AO', 'official_panel', 'authorized_import', 'EOD', 'internal', true, 'validated'),
    ('INE_IPI_OFICIAL', 'INE Angola — Índice de Produção Industrial (IPI)', 'AO', 'official', 'manual_curated', 'MONTHLY', 'pending_verification', false, 'pending')
ON CONFLICT (source_id) DO NOTHING;
