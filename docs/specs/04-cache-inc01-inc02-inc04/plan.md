# Plan 04: cache por empresa, sem respostas pessoais, e prefixo estável

## Fluxo do `/ask` depois da fase

```
personal = hr.is_personal(question)
if not personal:
    exact = cache.get_exact(tenant, question)          → exact_cache
    semantic = cache.get_semantic(tenant, embedding)   → semantic_cache
retrieval (por tenant) + hr-fake (se pessoal) → modelo
if not personal:
    cache.put_exact(tenant, ...) ; cache.put_semantic(tenant, ...)
```

## Arquivos

| Arquivo | Mudança |
|---|---|
| `app/assistant/db.py` | `tenant_id TEXT NOT NULL` em `answer_cache` e `semantic_cache`; índice `semantic_cache_tenant_idx` |
| `app/assistant/cache.py` | `exact_key(tenant_id, question)`; `get_exact`, `put_exact`, `get_semantic` (com `WHERE tenant_id = %s`) e `put_semantic` recebem o tenant |
| `app/assistant/main.py` | `is_personal` antes da consulta; pergunta pessoal pula a consulta e a gravação; span `ask` com `app.personal` e `app.cache.skipped` |
| `app/assistant/prompt.py` | `system_prompt()` = `MANUAL` + data e hora no fim |
| `app/tests/` | `test_cache.py` (conexão falsa que registra SQL e parâmetros), `test_ask.py` (dependências substituídas por mocks), `test_prompt.py` (prefixo estável) |
| `evals/pending-incidents.json` | sai cada incidente no commit que o corrige |

## ADRs

- `docs/adr/0001-cache-por-empresa-e-sem-respostas-pessoais.md` (Nível: solução): INC-01 e INC-02.
- `docs/adr/0003-system-prompt-com-prefixo-estavel.md` (Nível: software): INC-04, com o `cached_tokens` medido.
