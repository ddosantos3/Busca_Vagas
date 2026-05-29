# AGENTS.md Local - Busca_Vagas / Career Growth Copilot

## Jarvis

Jarvis coordena evolucoes deste repositorio como Tech Lead do projeto. Antes de implementar, deve retomar contexto, consultar `.jarvis/memoria`, preservar funcionalidades existentes e registrar decisoes, riscos e validacoes.

## Diretrizes do Projeto

- Preservar a base FastAPI, Jinja2, SQLite, coletores existentes, exportacoes e dashboard atual.
- Evoluir incrementalmente para plataforma configuravel de oportunidades, carreira, conteudo e networking.
- Suportar multiplos perfis profissionais e nichos, sem limitar a tecnologia.
- Manter prompts versionados em `app/ai/prompts`.
- Manter IA opcional: o projeto deve rodar sem `OPENAI_API_KEY`.

## Compliance

- Nao automatizar comentario, convite, mensagem direta ou scraping proibido em LinkedIn.
- Publicacao externa so pode ocorrer via API oficial, OAuth valido, configuracao explicita e conteudo aprovado.
- Sem API oficial, operar em modo manual com copia.
- Toda acao publica exige fluxo human-in-the-loop.
- Rascunhos devem usar status controlado: `DRAFT`, `REVIEW`, `APPROVED`, `REJECTED`, `PUBLISHED`, `COPIED`, `ARCHIVED`, `ERROR`.

## Gates de Entrega

- README atualizado.
- Memoria Jarvis atualizada.
- Riscos declarados.
- Testes ou estrategia de QA registrada.
- Segurança considerada.
- Commit semantico sugerido ou criado quando solicitado.
