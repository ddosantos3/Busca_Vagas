# Operação Local

## Fluxo recomendado

1. Instalar dependências.
2. Ajustar `.env` se necessário.
3. Subir `uvicorn app.main:app --reload`.
4. Abrir o dashboard.
5. Disparar coleta manual quando quiser validar fontes.

## Diretórios operacionais

- banco: `runtime/data/buscador.db`
- logs: `runtime/logs/`
- exports: `runtime/exports/`

## Observabilidade mínima

- histórico de rodadas em `pipeline_runs`
- status por fonte em `source_runs`
- arquivo de log da aplicação em `runtime/logs/application.log`
- arquivo de log por rodada em `runtime/logs/<run_id>.log`

## Reprocessamento

Endpoint disponível:

- `POST /api/pipeline/reprocess`

Uso inicial:

- recalcula filtros e score sobre a base persistida

## Cuidados

- fontes públicas podem variar ao longo do tempo
- LinkedIn guest search pode limitar detalhamento com 429
- fontes restritas permanecem encapsuladas sem bypass
