# Buscador de Vagas Remotas

Sistema profissional em Python para captação, filtragem, pontuação, priorização e visualização de vagas remotas em português do Brasil, com foco em suporte técnico.

## 1. Entendimento da demanda

O objetivo do projeto é reduzir garimpo manual e entregar uma visão acionável das melhores vagas remotas para suporte técnico, com:

- coleta automatizada em múltiplas fontes
- dicionário de busca editável em tela
- filtros configuráveis por arquivo
- motor de score explicável
- deduplicação robusta
- persistência local confiável
- exportação Excel
- dashboard analítico e operacional
- histórico de execuções
- scheduler recorrente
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

- Frontend: dashboard premium responsivo, com filtros, ranking, heatmap, tabela operacional, detalhes da vaga e gestão de status.
- Backend: API REST local, orquestração do pipeline e exposição de dados analíticos.
- Dados: schema SQLite com `jobs`, `pipeline_runs` e `source_runs`.
- Segurança: falhas controladas por fonte, sem burlar autenticação ou bloqueios técnicos.
- Integrações: coletores isolados por origem, com modo público ou restrito.
- Plataforma/DevOps: execução local simples, scheduler embarcado, logs e exports em `runtime/`.
- QA/Confiabilidade: testes para filtro, score e smoke da API; persistência idempotente por hash.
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

Além das regras técnicas, o usuário agora pode:

- editar os termos de busca diretamente no dashboard
- salvar um dicionário personalizado sem alterar arquivos
- rodar coleta usando os termos digitados em tela
- alternar a visualização entre:
  - tudo capturado
  - aprovadas pelo motor
  - fora do critério

Ou seja, o motor continua avaliando, mas o front não fica mais preso ao recorte rígido padrão.

## 8. Estratégia de score

Score configurável com explicação por vaga.

### Regras implementadas

- menos de 24h: `+3`
- empresa ou fonte estratégica: `+2`
- remoto BR: `+2`
- pleno/sênior/especialista/coordenador/lead: `+3`
- baixa concorrência ou nicho aderente: `+3`

### Persistência do score

Cada vaga salva:

- score final
- breakdown detalhado
- resumo legível

### Critério de corte

- score mínimo configurado: `7`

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

- visão geral de volume
- ranking principal
- busca ativa editável em tela
- filtros operacionais
- tabela com paginação
- filtro manual de escopo do motor
- score médio por fonte
- distribuição por fonte
- evolução diária
- heatmap de oportunidades recentes
- taxa de descarte
- detalhe da vaga
- atualização de status
- observação manual
- download do último Excel

## 11. Scheduler e operação

- scheduler padrão: a cada 2 horas
- janelas prioritárias destacadas:
  - `07:00-09:00`
  - `18:00-22:00`

O cron é configurável por `.env`.

## 12. Como rodar

### Instalação

```bash
python -m pip install -r requirements.txt
```

### Subir aplicação

```bash
uvicorn app.main:app --reload
```

Abra:

- `http://127.0.0.1:8000`

### Como usar a busca ativa

1. Digite um termo por linha no painel `Busca ativa`.
2. Clique em `Salvar dicionário` se quiser persistir a lista.
3. Clique em `Rodar com busca ativa` para disparar a coleta usando os termos atuais.
4. Use o filtro `Tudo capturado / Aprovadas pelo motor / Fora do critério` para explorar o resultado manualmente.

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
- filtros e score desacoplados
- histórico de execução
- export Excel
- testes críticos
- logs em arquivo
- scheduler interno
- API de saúde

### Testes implementados

- filtro aceita vaga aderente
- score aplica bônus esperados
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
- score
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
