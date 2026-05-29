-- Career Growth Copilot schema extension.
-- The application creates these tables automatically in app/repositories/sqlite.py.

-- Guarda os perfis profissionais configuraveis usados por vagas, noticias e conteudos.
CREATE TABLE IF NOT EXISTS professional_profiles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    area TEXT,
    current_role TEXT,
    desired_roles TEXT,
    professional_summary TEXT,
    primary_skills TEXT,
    secondary_skills TEXT,
    technologies TEXT,
    relevant_experiences TEXT,
    important_projects TEXT,
    seniority_level TEXT,
    location TEXT,
    work_model TEXT,
    salary_expectation TEXT,
    languages TEXT,
    target_segments TEXT,
    blocked_segments TEXT,
    communication_tone TEXT,
    positive_keywords TEXT,
    negative_keywords TEXT,
    default_hashtags TEXT,
    career_goal TEXT,
    is_active INTEGER DEFAULT 1,
    is_default INTEGER DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT
);

-- Guarda filtros e criterios de busca vinculados a um perfil profissional.
CREATE TABLE IF NOT EXISTS job_search_configs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    profile_id INTEGER NOT NULL,
    name TEXT NOT NULL,
    keywords TEXT,
    desired_roles TEXT,
    location TEXT,
    work_model TEXT,
    seniority TEXT,
    contract_type TEXT,
    salary_range TEXT,
    sources TEXT,
    target_companies TEXT,
    blocked_companies TEXT,
    required_technologies TEXT,
    desired_technologies TEXT,
    required_words TEXT,
    excluded_words TEXT,
    max_results INTEGER DEFAULT 50,
    search_period_days INTEGER DEFAULT 7,
    frequency TEXT,
    min_score_to_show INTEGER DEFAULT 50,
    min_score_for_ai INTEGER DEFAULT 70,
    is_active INTEGER DEFAULT 1,
    created_at TEXT NOT NULL,
    updated_at TEXT,
    FOREIGN KEY(profile_id) REFERENCES professional_profiles(id)
);

-- Guarda fontes configuraveis de vagas, noticias, RSS, APIs e URLs manuais.
CREATE TABLE IF NOT EXISTS source_configs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    source_type TEXT NOT NULL,
    url TEXT,
    niche TEXT,
    country TEXT,
    language TEXT,
    frequency TEXT,
    selector_rule TEXT,
    requires_api INTEGER DEFAULT 0,
    api_key_env TEXT,
    daily_limit INTEGER,
    is_active INTEGER DEFAULT 1,
    notes TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT
);

-- Guarda noticias coletadas ou cadastradas manualmente para classificacao de relevancia.
CREATE TABLE IF NOT EXISTS news_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    profile_id INTEGER,
    title TEXT NOT NULL,
    source TEXT,
    url TEXT,
    published_at TEXT,
    collected_at TEXT NOT NULL,
    summary TEXT,
    raw_content TEXT,
    relevance_score INTEGER,
    risk_level TEXT,
    market_impact TEXT,
    profile_connection TEXT,
    recommendation TEXT,
    status TEXT DEFAULT 'NEW',
    FOREIGN KEY(profile_id) REFERENCES professional_profiles(id)
);

-- Guarda a analise de aderencia IA/heuristica feita para cada vaga e perfil.
CREATE TABLE IF NOT EXISTS ai_job_analysis (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    job_id TEXT NOT NULL,
    profile_id INTEGER NOT NULL,
    score INTEGER NOT NULL,
    fit_level TEXT,
    reason TEXT,
    strengths TEXT,
    gaps TEXT,
    found_keywords TEXT,
    missing_keywords TEXT,
    recommended_action TEXT,
    recruiter_message TEXT,
    user_summary TEXT,
    generates_linkedin_content INTEGER DEFAULT 0,
    post_idea TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY(profile_id) REFERENCES professional_profiles(id)
);

-- Guarda rascunhos de posts, comentarios e mensagens sujeitos a aprovacao humana.
CREATE TABLE IF NOT EXISTS content_drafts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    profile_id INTEGER,
    source_type TEXT NOT NULL,
    source_id TEXT,
    platform TEXT DEFAULT 'linkedin',
    title TEXT NOT NULL,
    content TEXT NOT NULL,
    short_version TEXT,
    technical_version TEXT,
    hashtags TEXT,
    cta TEXT,
    suggested_image TEXT,
    fixed_comment TEXT,
    risk_level TEXT DEFAULT 'LOW',
    status TEXT NOT NULL DEFAULT 'DRAFT',
    origin TEXT,
    prompt_name TEXT,
    prompt_version TEXT,
    created_by TEXT,
    approved_by TEXT,
    copied_by TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT,
    approved_at TEXT,
    published_at TEXT,
    copied_at TEXT,
    rejection_reason TEXT,
    FOREIGN KEY(profile_id) REFERENCES professional_profiles(id)
);

-- Guarda pessoas ou tipos de pessoas recomendadas para networking manual.
CREATE TABLE IF NOT EXISTS recruiter_targets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    profile_id INTEGER,
    name TEXT,
    target_type TEXT,
    role TEXT,
    company TEXT,
    segment TEXT,
    location TEXT,
    profile_url TEXT,
    reason TEXT,
    priority TEXT,
    connection_message TEXT,
    followup_message TEXT,
    comment_suggestion TEXT,
    status TEXT DEFAULT 'A_MAPEAR',
    last_interaction_at TEXT,
    next_action_at TEXT,
    notes TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT,
    FOREIGN KEY(profile_id) REFERENCES professional_profiles(id)
);

-- Guarda logs de copia/publicacao para auditoria e rastreabilidade.
CREATE TABLE IF NOT EXISTS publishing_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    content_draft_id INTEGER NOT NULL,
    platform TEXT NOT NULL,
    action TEXT NOT NULL,
    status TEXT NOT NULL,
    request_payload TEXT,
    response_payload TEXT,
    error_message TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY(content_draft_id) REFERENCES content_drafts(id)
);

-- Guarda logs de execucao de agentes de IA, prompts e estimativas de custo.
CREATE TABLE IF NOT EXISTS ai_execution_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_name TEXT NOT NULL,
    profile_id INTEGER,
    input_reference TEXT,
    prompt_name TEXT,
    model TEXT,
    tokens_input INTEGER,
    tokens_output INTEGER,
    estimated_cost TEXT,
    status TEXT,
    error_message TEXT,
    created_at TEXT NOT NULL
);
