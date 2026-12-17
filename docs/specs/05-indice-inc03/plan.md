# Plan 05: o índice acompanha os documentos

## Fluxo do reindex depois da fase

```
documentos da empresa  ─┐
trechos indexados      ─┴─► novos/alterados → delete + insert numa transação → indexed
                            sem mudança      → unchanged
                            doc_id sem documento → delete dos trechos → removed
indexed ou removed? ──► cache.invalidate(tenant) → caches_invalidated
```

## Arquivos

| Arquivo | Mudança |
|---|---|
| `app/assistant/knowledge.py` | `reindex` remove os trechos órfãos, grava cada documento numa transação e chama `cache.invalidate` quando algo mudou; resumo com `removed` e `caches_invalidated` |
| `app/assistant/cache.py` | `invalidate(tenant_id)`: apaga `answer_cache` e `semantic_cache` da empresa |
| `app/tests/support.py` | `FakeConnection` (movida de `test_cache.py`) com resultados por trecho de SQL e `transaction()` |
| `app/tests/test_knowledge.py` | reindex: órfãos, transação, idempotência e invalidação |
| `evals/pending-incidents.json` | INC-03 sai no commit que fecha o incidente |

## ADR

`docs/adr/0002-reindex-remove-orfaos-e-invalida-caches.md` (Nível: solução).
