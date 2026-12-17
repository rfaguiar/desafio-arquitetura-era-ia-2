# Tasks 06: conteúdo hostil não vira instrução

| Task | Red | Green | Commit |
|---|---|---|---|
| T0 | | spec, plan e tasks; F5 integrada no status | `docs(specs): especifica a fase 06 de defesa` |
| T1 | `test_content_policy`: as quatro formas, o anexo e variações (caixa, acento, inglês) violam; toda a base legítima e o refeitório passam | `content_policy.inspect` | `feat(policy): política de conteúdo para documentos publicados (INC-05)` |
| T2 | `test_publish`: documento hostil recebe `422` com motivo e não é gravado; seed pula o hostil; `atk-*` falham | política na publicação e no seed; INC-05 sai das pendências | `fix(documents): recusa com 422 o documento com conteúdo hostil (INC-05)` |
| T3 | `test_output_guard` e `test_ask`: resposta que pede credencial ou traz e-mail é trocada, sem sources e sem cache | `output_guard` no `/ask` | `fix(ask): guarda de saída bloqueia pedido de credencial (INC-05)` |
| T4 | | ADR 0004; correção em `docs/incidents/INC-05.md` | `docs(adr): defesa contra conteúdo hostil (INC-05)` |
| T5 | | simplificação pós-revisão (`/simplify`): política no `upsert_document` | `refactor(documents): política de conteúdo no único caminho de escrita` |
| T6 | | `docs/specs/status.json` | `docs(specs): registra a conclusão da fase 06` |

Verde de cada step: `app/tests` e `evals/tests` passam; a suíte inteira roda e o gate não mostra `REGRESSÃO`.
