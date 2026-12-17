# Tasks 04: cache por empresa, sem respostas pessoais, e prefixo estável

| Task | Red | Green | Commit |
|---|---|---|---|
| T0 | | spec, plan e tasks | `docs(specs): especifica a fase 04 de cache e prefixo` |
| T1 | `test_cache`: a chave e a busca semântica dependem do tenant; `inc01-*` falham | `tenant_id` no schema e em `cache.py`; INC-01 sai das pendências | `fix(cache): separa os caches por empresa (INC-01)` |
| T2 | `test_ask`: pergunta pessoal não consulta nem grava cache; `inc02-*` falham | `is_personal` antes da consulta em `main.ask`; INC-02 sai das pendências | `fix(cache): pergunta pessoal não lê nem grava cache (INC-02)` |
| T3 | `test_prompt`: duas chamadas compartilham o `MANUAL` como prefixo e o system tem a data; `inc04-prefixo-cache` falha | data e hora no fim do system; INC-04 sai das pendências | `fix(prompt): data e hora no fim do system para reaproveitar o prefixo (INC-04)` |
| T4 | | ADR 0001 e 0003; correção em `docs/incidents/INC-01, 02 e 04` | `docs(adr): cache por empresa e prefixo estável (INC-01, INC-02, INC-04)` |
| T5 | | simplificação pós-revisão (`/simplify`) | `refactor(cache): simplifica o retorno do cache semântico e os testes da fase 04` |
| T6 | | `docs/specs/status.json` | `docs(specs): registra a conclusão da fase 04` |

Verde de cada step: `app/tests` e `evals/tests` passam; a suíte inteira roda e o gate não mostra `REGRESSÃO`.
