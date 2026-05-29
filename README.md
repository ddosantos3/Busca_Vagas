# Career Growth Copilot

Sistema profissional em Python para captacao, filtragem, pontuacao, priorizacao e visualizacao de vagas, agora evoluido para uma plataforma configuravel de inteligencia profissional, oportunidades, networking, conteudo estrategico e posicionamento digital.

## 0. Evolucao atual

O projeto deixou de ser apenas um buscador de vagas e ganhou a base do **Agente de Oportunidades e Posicionamento Profissional**.

O sistema agora cruza:

- vagas e empresas;
- perfis profissionais configuraveis;
- criterios de busca por perfil;
- fontes configuraveis;
- noticias e tendencias;
- rascunhos de conteudo;
- contatos estrategicos;
- logs de IA e publicacao;
- aprovacao humana.

Saidas disponiveis nesta fase:

- analise inteligente de aderencia de vagas;
- score IA de 0 a 100;
- recomendacao de candidatura;
- mensagem sugerida para recrutador;
- rascunhos de posts para LinkedIn;
- comentarios estrategicos;
- radar de noticias;
- sugestoes de networking;
- central de aprovacao humana.
- exportacoes JSON, CSV, Markdown e Excel das novas entidades.

Rotas principais:

- `/`: dashboard de busca de vagas existente;
- `/career`: dashboard estrategico;
- `/career/profiles`: perfis profissionais;
- `/career/job-search-config`: configuracao de buscas;
- `/career/source-config`: fontes;
- `/career/ai-job-analysis`: analise IA de vagas;
- `/career/news-radar`: noticias e tendencias;
- `/career/content-strategy`: geracao de conteudo;
- `/career/content-drafts`: rascunhos;
- `/career/networking-targets`: networking estrategico;
- `/career/approval-center`: aprovacao e logs.

Exportacao via API:

```text
/api/career/export/profiles?format=json
/api/career/export/ai_job_analysis?format=xlsx
/api/career/export/news?format=csv
/api/career/export/drafts?format=markdown
/api/career/export/recruiter_targets?format=xlsx
```

### Arquitetura adicionada

```text
app/
  agents/          # agentes de oportunidade, conteudo, noticias, networking, aprovacao e publicacao
  ai/              # schemas, cliente LLM opcional e prompts versionados
  integrations/    # RSS, LinkedIn API oficial futura, GitHub e importacao manual
  services/        # pipelines de perfil, vagas, noticias, conteudo, aprovacao e networking
  web/templates/   # telas do Career Growth Copilot
```

O SQLite e inicializado automaticamente com novas tabelas para:

- `professional_profiles`
- `job_search_configs`
- `source_configs`
- `news_items`
- `ai_job_analysis`
- `content_drafts`
- `recruiter_targets`
- `publishing_logs`
- `ai_execution_logs`

O script SQL equivalente esta em [`docs/sql/career_growth_schema.sql`](docs/sql/career_growth_schema.sql).

### IA e OpenAI

A camada de IA foi criada com `LangChain`, `LangGraph` preparado em dependencia, `langchain-openai`, prompts Markdown versionados e schemas Pydantic.

Por seguranca operacional e para permitir testes locais, os agentes possuem heuristicas deterministicas quando `OPENAI_API_KEY` nao esta configurada. Com `ENABLE_AI_ANALYSIS=true` e chave OpenAI valida, o wrapper `app/ai/llm_client.py` fica pronto para acoplar chamadas LLM por prompt.

### Aprovacao humana e LinkedIn

O sistema nao e um bot automatico de LinkedIn.

Regras implementadas:

- nenhum comentario, convite ou mensagem direta e executado automaticamente;
- rascunhos nascem como `DRAFT`;
- publicacao/copia exige status `APPROVED`;
- sem API oficial configurada, o fluxo permanece manual;
- toda tentativa de copia/publicacao gera log em `publishing_logs`;
- execucoes de IA geram log em `ai_execution_logs`.

Status de conteudo:

```text
DRAFT -> REVIEW -> APPROVED -> COPIED/PUBLISHED -> ARCHIVED
```

### Como usar a nova camada

1. Acesse `/career/profiles` e cadastre ou revise o perfil profissional.
2. Acesse `/career/job-search-config` e crie uma busca vinculada ao perfil.
3. Use `/` para coletar vagas ou cadastre fontes em `/career/source-config`.
4. Acesse `/career/ai-job-analysis` e gere analises de aderencia.
5. Use `/career/content-strategy` para gerar posts ou comentarios.
6. Revise tudo em `/career/content-drafts` ou `/career/approval-center`.
7. Aprove manualmente antes de copiar ou publicar por API oficial futura.

### Variaveis novas

```env
OPENAI_API_KEY=
OPENAI_MODEL=gpt-4o-mini
LANGCHAIN_TRACING_V2=false
LANGCHAIN_API_KEY=
LANGCHAIN_PROJECT=busca-vagas-career-copilot
LINKEDIN_CLIENT_ID=
LINKEDIN_CLIENT_SECRET=
LINKEDIN_REDIRECT_URI=
LINKEDIN_ACCESS_TOKEN=
NEWS_API_KEY=
SERPAPI_API_KEY=
DATABASE_URL=sqlite:///./runtime/data/buscador.db
ENABLE_SCHEDULER=false
ENABLE_LINKEDIN_PUBLISHING=false
ENABLE_AI_ANALYSIS=true
```

### Roadmap da evolucao

1. Conectar prompts reais OpenAI para analises e geracao estruturada.
2. Criar estrategia semanal com consolidacao de mercado.
3. Adicionar exportacoes CSV/Markdown/JSON para as novas entidades.
4. Evoluir para Postgres/Supabase quando houver multiusuario.
5. Adicionar Docker, GitHub Actions e deploy Render/Railway/Oracle Cloud.
6. Integrar LinkedIn somente por API oficial, OAuth e permissao explicita.

## 1. Entendimento da demanda

O objetivo do projeto é reduzir garimpo manual e entregar uma visão acionável das melhores vagas remotas para suporte técnico, com:

- coleta automatizada em múltiplas fontes
- busca manual digitavel em tela com filtros logo abaixo da busca
- filtros configuráveis por arquivo
- retorno imediato dos resultados da busca
- deduplicação robusta
- persistência local confiável
- exportação Excel
- dashboard operacional focado em leitura e triagem
- histórico de execuções
- execução manual sob demanda
- base pronta para produção local

## 2. Arquitetura proposta

Foi adotada uma arquitetura Python-first full web, porque o ambiente local disponível não possui Node.js e o projeto precisava sair funcional, elegante e pronto para operação local sem depender de uma toolchain adicional.

### Stack escolhida

- Backend/API: FastAPI
- Dashboard web: Jinja2 + JavaScript modular + CSS custom responsivo
- Coleta HTTP: `httpx` com retries via `tenacity`
- Parsing HTML: `beautifulsoup4`
- Persistência local: SQLite com camada de repositório própria
- Scheduler: APScheduler
- Exportação Excel: openpyxl
- Configuração: TOML + `.env`
- Testes: pytest

### Justificativa da stack

- `FastAPI` entrega API clara, leve e pronta para evolução.
- `SQLite` é suficiente para base local confiável, simples de operar e fácil de evoluir para Postgres no futuro.
- `TOML` centraliza regras sem hardcode rígido e sem dependência extra de parser.
- `Jinja2 + JS/CSS custom` evita depender de Node no ambiente atual, mantendo um frontend moderno e profissional.
- `APScheduler` evita solução caseira para execução recorrente.

## 3. Decisão arquitetural por camada

- Frontend: dashboard premium responsivo, com bloco de busca no topo, filtros manuais integrados, tabela operacional e detalhes essenciais da vaga.
- Backend: API REST local, orquestração do pipeline e exposição de dados analíticos.
- Dados: schema SQLite com `jobs`, `pipeline_runs` e `source_runs`.
- Segurança: falhas controladas por fonte, sem burlar autenticação ou bloqueios técnicos.
- Integrações: coletores isolados por origem, com modo público ou restrito.
- Plataforma/DevOps: execução local simples, modo manual por padrão, logs e exports em `runtime/`.
- QA/Confiabilidade: testes de API e fluxo de busca manual; persistência idempotente por hash.
- Observabilidade/Performance: logs consistentes, histórico por execução, métricas resumidas e export por rodada.
- Design System: tokens visuais, cards, painéis, contraste e layout responsivo com linguagem de produto sério.

## 4. Estrutura de pastas

```text
app/
  api/               # rotas HTTP
  collectors/        # conectores por fonte
  core/              # config, logging, utilitários, cliente HTTP
  domain/            # enums e modelos
  repositories/      # acesso SQLite
  services/          # filtro, score, pipeline, analytics, export, scheduler
  web/               # templates, CSS e JS do dashboard
config/
  defaults.toml      # regras centrais do sistema
docs/
  architecture.md
  operations.md
runtime/
  data/              # banco local SQLite
  exports/           # arquivos Excel gerados
  logs/              # logs da aplicação e por execução
tests/
```

## 5. Modelagem de dados

### Estrutura principal por vaga

- `company_name`
- `title`
- `seniority`
- `employment_type`
- `published_at`
- `detail_url`
- `public_email`
- `score`
- `status`

### Campos adicionais implementados

- `source_name`
- `source_label`
- `source_category`
- `strategic_relevance`
- `company_type`
- `location_text`
- `remote_br`
- `brazil_context`
- `language_context`
- `collected_at`
- `job_hash`
- `score_breakdown`
- `score_summary`
- `keywords_matched`
- `filter_reasons`
- `discard_reason`
- `company_domain`
- `contact_status`
- `contact_inference`
- `recruiter_reference`
- `description_summary`
- `description_text`
- `competition_signal`
- `first_seen_at`
- `last_seen_at`
- `last_run_id`
- `notes`

### Estratégia de chave única

O sistema gera `job_hash` estável a partir de:

- fonte
- cargo
- empresa
- URL
- identificador externo quando disponível

Isso evita duplicidade entre rodadas e permite upsert previsível.

## 6. Estratégia de coleta por fonte

### Fontes públicas implementadas

- LinkedIn guest search
- GeekHunter
- Robert Half
- Michael Page

### Fontes com tratamento explícito de restrição

- Otta / Welcome to the Jungle
- Wellfound

Essas fontes foram encapsuladas como coletores restritos. O sistema registra a indisponibilidade com falha controlada e segue a rodada sem tentar burlar autenticação, redirect ou bloqueios.

### Fonte best-effort

- Remotar

Hoje a fonte é consultada em modo público best-effort. Se não houver cards públicos utilizáveis na resposta atual, a execução segue sem quebrar a rodada.

### Princípios de integração

- coletores isolados por fonte
- retries conscientes
- timeouts
- sem scraping agressivo
- sem bypass de autenticação
- falha parcial não derruba o pipeline inteiro

## 7. Estratégia de filtros

As regras vivem em [`config/defaults.toml`](config/defaults.toml).

Filtros implementados:

- janela temporal configurável, com padrão de 48h
- exigência de remoto por padrão
- híbrido desabilitado por padrão
- contexto Brasil/português obrigatório
- exclusão de júnior, trainee, estágio e aprendiz
- exclusão de termos negativos como `call center`, `SAC` e `atendimento receptivo`
- dicionário configurável de busca com sinônimos

### Interação manual no front

O fluxo atual do dashboard é manual e imediato:

- o usuário digita a vaga desejada no bloco principal do topo
- dispara a busca na hora, sem agendamento
- a busca consulta as fontes habilitadas na configuração atual
- recebe apenas as vagas relacionadas ao termo pesquisado
- refina o conjunto retornado com filtros manuais logo abaixo do campo de busca

## 8. Estratégia da busca atual

O produto está operando em modo de busca manual sob demanda.

### Comportamento atual

- a coleta roda de forma síncrona ao clicar em `Iniciar busca`
- o backend persiste os resultados da rodada no SQLite
- a interface mostra somente a execução mais recente da busca ativa
- as fontes habilitadas são consultadas em paralelo para reduzir tempo de espera
- os detalhes completos da vaga são enriquecidos sob demanda ao abrir o painel lateral
- score e validação técnica deixaram de participar do fluxo manual principal
- ainda existe exportação Excel da última execução

## 9. Persistência e Excel

### Banco local

SQLite com:

- `jobs`
- `pipeline_runs`
- `source_runs`

### Excel

Cada rodada gera um arquivo `.xlsx` em `runtime/exports/` com:

- aba `vagas`
- aba `execucao`

## 10. Dashboard

O dashboard cobre:

- busca ativa digitável em tela
- filtros manuais logo abaixo do campo de busca
- faixa compacta com quantidade de resultados, fontes consultadas e última atualização
- tabela com paginação
- detalhe da vaga com dados essenciais
- link direto para abrir a vaga no site real
- feedback compacto da última busca
- download do último Excel

## 11. Scheduler e operação

- o fluxo padrão agora é manual e sob demanda
- nenhuma busca automática é iniciada ao subir a aplicação
- o scheduler permanece apenas como capacidade futura e está desabilitado por padrão no `.env`

## 12. Como rodar

### Instalação no Windows

Pré-requisito:

- Python 3.11 ou superior instalado e disponível no terminal.

No PowerShell, dentro da pasta do projeto, crie o ambiente virtual:

```powershell
python -m venv .venv
```

Ative o ambiente virtual:

```powershell
.\.venv\Scripts\Activate.ps1
```

Se o PowerShell bloquear a ativação por política de execução, rode:

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

Depois feche e abra o PowerShell novamente, entre na pasta do projeto e ative a `.venv` outra vez.

Atualize o `pip`:

```powershell
python -m pip install --upgrade pip
```

Instale as dependências do projeto:

```powershell
python -m pip install -r requirements.txt
```

Alternativa pelo Prompt de Comando, se preferir usar `cmd`:

```bat
python -m venv .venv
.\.venv\Scripts\activate.bat
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Quando o ambiente estiver ativo, o terminal deve mostrar `(.venv)` antes do caminho.

### Instalação em Linux, WSL ou macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### Subir aplicação

```bash
python -m uvicorn app.main:app --reload
```

### Subir aplicação por duplo clique no Windows

Você também pode usar o arquivo [`iniciar_app.bat`](iniciar_app.bat).

- ele abre uma janela do PowerShell automaticamente
- usa a Python da `.venv`
- executa `uvicorn app.main:app --reload`

Abra:

- `http://127.0.0.1:8000`

### Como usar a busca ativa

1. Digite a vaga desejada no bloco superior de busca.
2. Clique em `Iniciar busca` para executar a busca imediatamente.
3. Use os filtros manuais logo abaixo da busca para refinar somente os resultados da busca atual.
4. Abra a vaga pelo botao no painel de detalhes quando quiser validar a oportunidade na origem.

### Rodar testes

```bash
python -m pytest -q
```

## 13. Variáveis de ambiente

Consulte [`.env.example`](.env.example).

Principais variáveis:

- `APP_CONFIG_PATH`
- `APP_DATA_DIR`
- `APP_EXPORT_DIR`
- `APP_LOG_DIR`
- `APP_SCHEDULER_ENABLED`
- `APP_SCHEDULER_CRON`
- `OPENAI_API_KEY`
- `OPENAI_MODEL`
- `DATABASE_URL`
- `ENABLE_AI_ANALYSIS`
- `ENABLE_LINKEDIN_PUBLISHING`
- `LINKEDIN_ACCESS_TOKEN`

## 14. Qualidade e confiabilidade

### O que já nasce coberto

- camada de repositório isolada
- deduplicação por hash
- busca manual síncrona com retorno imediato
- histórico de execução
- export Excel
- testes críticos
- logs em arquivo
- scheduler desabilitado por padrão
- API de saúde

### Testes implementados

- busca manual usa query e respeita as fontes habilitadas na configuracao
- endpoints de jobs respeitam persistência e filtros
- smoke da API com item persistido
- cadastro de perfil profissional
- configuracao de busca por perfil
- analise de vaga com schema valido
- classificacao de baixa e alta aderencia
- noticia irrelevante descartada
- noticia relevante gerando rascunho
- bloqueio de publicacao sem aprovacao
- copia de conteudo aprovado com log
- multi-perfil e perfil nao tech
- bloqueio de automacao LinkedIn sem aprovacao

## 15. Segurança, compliance e riscos

### Decisões de segurança

- nenhuma fonte restrita é burlada
- falhas externas não derrubam a rodada inteira
- contatos só são gravados quando públicos
- domínio só é identificado quando realmente observável
- inferência não é mascarada como dado confirmado
- nenhuma acao publica e executada sem aprovacao humana
- LinkedIn opera em modo manual quando API oficial nao esta configurada
- mensagens, comentarios e convites sao apenas sugestoes
- rascunhos e publicacoes registram status e logs

### Riscos e trade-offs atuais

- LinkedIn guest search pode responder com 429 em enriquecimento detalhado.
- Algumas fontes públicas retornam resultados amplos demais e dependem fortemente do filtro.
- Otta e Wellfound exigem integração futura via fluxo autenticado/permitido.
- Remotar depende da forma atual como os cards públicos aparecem na resposta.

## 16. README como contrato vivo

Este README já documenta:

- arquitetura
- stack
- execução
- limitações
- fontes
- filtros
- operação
- critérios de qualidade

## 17. Próximos passos recomendados

1. Adicionar paginação real por fonte e limitação de enriquecimento mais inteligente para reduzir 429 no LinkedIn.
2. Evoluir a camada de dados para armazenar snapshots brutos por execução e permitir reprocessamento mais completo.
3. Introduzir autenticação opcional no dashboard para uso multiusuário local/rede.
4. Adicionar fontes oficiais adicionais e integrações autenticadas somente quando houver caminho legítimo.
5. Preparar migração opcional para Postgres e fila de jobs quando a escala crescer.
6. Conectar LLMs aos prompts versionados e validar custo/tokens por execucao.
7. Expandir exportacoes das novas entidades para CSV, Markdown e JSON.

## 18. Commits semânticos sugeridos por etapa

- `feat(core): estruturar base do sistema de captação e dashboard`
- `feat(collectors): adicionar coletores públicos e tratamento para fontes restritas`
- `feat(pipeline): implementar filtros, score, deduplicação e exportação excel`
- `feat(web): entregar dashboard analítico e operacional responsivo`
- `test(qa): adicionar testes críticos de filtro, score e api`
- `docs(readme): documentar arquitetura, operação e roadmap`

## 19. Arquivos principais

- [app/main.py](app/main.py)
- [config/defaults.toml](config/defaults.toml)
- [app/services/pipeline.py](app/services/pipeline.py)
- [app/services/filter_engine.py](app/services/filter_engine.py)
- [app/services/score_engine.py](app/services/score_engine.py)
- [app/repositories/sqlite.py](app/repositories/sqlite.py)
- [app/api/routes.py](app/api/routes.py)
- [app/web/templates/index.html](app/web/templates/index.html)
- [app/web/static/css/app.css](app/web/static/css/app.css)
- [app/web/static/js/dashboard.js](app/web/static/js/dashboard.js)
