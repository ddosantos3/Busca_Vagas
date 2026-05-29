# Riscos e Gaps

- A integracao real com LinkedIn depende de API oficial, OAuth e permissoes validas.
- OpenAI/LangChain devem funcionar como capacidade opcional quando `OPENAI_API_KEY` estiver configurada.
- Noticias via RSS dependem de fontes validas configuradas pelo usuario.
- A primeira entrega deve priorizar arquitetura funcional e extensivel, nao automacao publica.
- A publicacao LinkedIn oficial esta propositalmente em modo seguro/placeholder ate haver OAuth completo.
- Os agentes usam heuristicas locais nesta fase; a qualidade semantica melhora quando prompts forem conectados ao LLM.
- Algumas configuracoes estrategicas estao em `app_settings`, suficiente para MVP, mas menos robusto que tabelas dedicadas.
- O pytest padrao falhava por captura do ambiente; `pytest.ini` desabilita captura para tornar a suite reprodutivel localmente.
- Comentarios muito detalhados podem envelhecer se o comportamento mudar; manter docstrings junto das alteracoes futuras.
