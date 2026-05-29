# Decisoes Tecnicas

- Preservar a base FastAPI/Jinja2/SQLite existente.
- Adicionar tabelas novas no inicializador do repositorio, sem quebrar as tabelas atuais.
- Implementar agentes como classes Python modulares com heuristicas deterministicas e LLM opcional.
- Manter chamadas OpenAI/LangChain opcionais para permitir testes offline.
- Tratar publicacao LinkedIn como integracao oficial opcional, bloqueada por configuracao e status `APPROVED`.
- Criar prompts versionados em Markdown.
- Criar `AGENTS.md` local resumindo regras de Jarvis, compliance e gates.
- Usar `app_settings` para configuracoes estrategicas de noticias e conteudo que ainda nao exigem tabela dedicada.
- Adicionar `pytest.ini` com `-s` porque a captura padrao do pytest falha neste mount Windows/WSL antes da coleta.
- Expor exportacoes via `/api/career/export/{entity}?format=json|csv|markdown|xlsx`.
