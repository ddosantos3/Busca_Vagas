# Buscador de Vagas Remotas

Sistema profissional em Python para captação, filtragem, pontuação, priorização e visualização de vagas remotas em português do Brasil, com foco em suporte técnico.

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

### Instalação

```bash
python -m pip install -r requirements.txt
```

### Subir aplicação

```bash
uvicorn app.main:app --reload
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

## 15. Segurança, compliance e riscos

### Decisões de segurança

- nenhuma fonte restrita é burlada
- falhas externas não derrubam a rodada inteira
- contatos só são gravados quando públicos
- domínio só é identificado quando realmente observável
- inferência não é mascarada como dado confirmado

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
