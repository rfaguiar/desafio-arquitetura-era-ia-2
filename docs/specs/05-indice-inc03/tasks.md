# Tasks 05: o índice acompanha os documentos

| Task | Red | Green | Commit |
|---|---|---|---|
| T0 | | spec, plan e tasks; F4 integrada no status | `docs(specs): especifica a fase 05 do índice` |
| T1 | `test_knowledge`: reindex apaga os trechos de documento removido e grava cada documento numa transação; `inc03-revogacao-pergunta-nova` falha | `reindex` remove órfãos | `fix(knowledge): reindex remove os trechos de documentos removidos (INC-03)` |
| T2 | `test_knowledge` e `test_cache`: reindex com mudança invalida os caches da empresa, sem mudança não; `inc03-revogacao-pergunta-repetida` e `inc03-versao-alterada` falham | `cache.invalidate` chamado pelo `reindex`; INC-03 sai das pendências | `fix(knowledge): publicação e remoção invalidam os caches da empresa (INC-03)` |
| T3 | | ADR 0002; correção em `docs/incidents/INC-03.md` | `docs(adr): reindex remove órfãos e invalida caches (INC-03)` |
| T4 | | simplificação pós-revisão (`/simplify`) | `refactor(knowledge): remove órfãos na mesma conexão da leitura e simplifica os testes` |
| T5 | | `docs/specs/status.json` | `docs(specs): registra a conclusão da fase 05` |

Verde de cada step: `app/tests` e `evals/tests` passam; a suíte inteira roda e o gate não mostra `REGRESSÃO`.
