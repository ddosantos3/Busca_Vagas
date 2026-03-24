# Arquitetura

```mermaid
flowchart LR
  A[Scheduler / Trigger manual] --> B[PipelineService]
  B --> C[Collectors por fonte]
  C --> D[Enriquecimento]
  D --> E[FilterEngine]
  E --> F[ScoreEngine]
  F --> G[SQLiteRepository]
  G --> H[Dashboard API]
  G --> I[ExcelExporter]
  H --> J[Dashboard Web]
```

## Componentes

- `collectors/`: integração isolada por fonte
- `services/filter_engine.py`: regras de descarte
- `services/score_engine.py`: score explicável
- `repositories/sqlite.py`: persistência, histórico e consultas analíticas
- `services/pipeline.py`: orquestração da rodada
- `services/scheduler.py`: execução recorrente
- `api/routes.py`: API e ações operacionais
- `web/`: frontend do dashboard

## Evolução prevista

- snapshots brutos por vaga
- filas de processamento
- Postgres opcional
- autenticação do dashboard
- novas fontes e conectores autenticados legítimos

