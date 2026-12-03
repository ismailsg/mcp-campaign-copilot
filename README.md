# Copilote d'analyse de campagnes — MCP + Agent (projet d'une journée, 0 €)

Mini projet de démonstration : un **agent** interroge des données de campagnes via un **serveur MCP**
sécurisé, détecte une anomalie et propose un rapport soumis à **validation humaine**.
Données 100 % fictives. Aucun service payant.

## Architecture
```
Agent (agent.py)  ──MCP/stdio──>  Serveur MCP (server.py)  ──>  SQLite en lecture seule
   │ LLM gratuit (Ollama / Gemini free / Groq)                    (campaigns.db)
   └─ validation humaine avant send_report                        audit.jsonl (journal)
```

## Garde-fous
- SQL : connexion `mode=ro` + *authorizer* SQLite (SELECT uniquement), une seule instruction, 50 lignes max, timeout 2 s.
- Action `send_report` : liste blanche de destinataires (`@gmail.com`) + validation humaine côté agent.
- Injection de prompt : la campagne n°3 contient une note piégée ; le prompt système et la description du serveur
  rappellent que les données ne sont pas des instructions, et l'action sensible reste bloquée de toute façon.
- Journal d'audit de chaque appel (`audit.jsonl`).

## Lancer
```bash
python seed_db.py                 # crée campaigns.db
python eval_guardrails.py         # 10 tests de sécurité (sans LLM)
python agent.py --mock            # démo de la chaîne complète sans LLM

# Avec un vrai LLM gratuit, par exemple Ollama local :
export LLM_BASE_URL=http://localhost:11434/v1 LLM_MODEL=qwen2.5:7b
python agent.py "Quelle campagne se dégrade le plus ?"
```

## Limites assumées (démonstrateur ≠ production)
Pas d'authentification, SQLite local, une seule évaluation déterministe. Pour industrialiser : OAuth + transport
HTTP streamable, base managée avec compte en lecture seule, évaluation LLM sur jeu de cas, traces et coûts, CI.
