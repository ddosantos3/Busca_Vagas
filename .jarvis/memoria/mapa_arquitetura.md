# Mapa de Arquitetura

Camadas planejadas:
- Busca: coletores existentes, RSS, fontes manuais e APIs permitidas.
- Classificacao: score tradicional + score IA/semantico.
- Geracao IA: agentes de vaga, conteudo, noticias e networking.
- Aprovacao humana: servico e central de rascunhos.
- Execucao/publicacao: copia manual e API oficial opcional.

Novos pacotes previstos:
- `app/agents`
- `app/ai`
- `app/integrations`
- novos servicos em `app/services`
- novas telas em `app/web/templates`

Pacotes implementados:
- `app/agents/career_orchestrator.py`
- `app/agents/job_fit_agent.py`
- `app/agents/linkedin_content_agent.py`
- `app/agents/news_intelligence_agent.py`
- `app/agents/recruiter_strategy_agent.py`
- `app/agents/approval_agent.py`
- `app/agents/publishing_agent.py`
- `app/ai/llm_client.py`
- `app/ai/schemas.py`
- `app/ai/prompts/*.md`
- `app/integrations/rss_reader.py`
- `app/integrations/news_sources.py`
- `app/integrations/linkedin_api.py`
- `app/integrations/github_reader.py`
- `app/integrations/manual_importer.py`
