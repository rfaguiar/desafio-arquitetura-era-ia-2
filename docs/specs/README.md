# Specs (Spec-Driven Development)

Cada fase do desafio tem uma pasta `NN-<fase>/` com três arquivos, escritos antes do código:

| Arquivo | Conteúdo |
|---|---|
| `spec.md` | problema, requisitos `R-x` (cada um citando a seção ou o critério do `DESAFIO.md`), critérios de aceite em Dado/Quando/Então, fora de escopo e zonas cinzentas decididas |
| `plan.md` | design técnico, arquivos tocados e ADR afetado |
| `tasks.md` | steps `T1..Tn`; cada step é um ciclo red→green da skill `tdd` e vira um commit |

O plano geral está em [`../desafio-plan.md`](../desafio-plan.md). As regras de branch, commit e PR estão no [`AGENTS.md`](../../AGENTS.md).

## Fases

| Fase | Branch | Requisito do DESAFIO |
|---|---|---|
| 00 | `feature/sdd-setup` | preparação (ferramental, plano) |
| 01 | `feature/diagnostico-incidentes` | Req. 1 |
| 02 | `feature/suite-baseline` | Req. 2 e tag `v1-baseline` |
| 03 | `feature/telemetria-collector` | Req. 3 (INC-06) |
| 04 | `feature/cache-inc01-inc02-inc04` | Req. 4 |
| 05 | `feature/indice-inc03` | Req. 5 |
| 06 | `feature/defesa-inc05` | Req. 6 |
| 07 | `feature/gate-ci` | Req. 7 |
| 08 | `feature/decisoes-docs` | Req. 8 e README |
| 09 | `fix/verificacao-final` | Roteiro do avaliador completo |
| 10 | `fix/achados-auditoria` | Achados da auditoria contra o DESAFIO (Req. 1, 3, 6, 7 e 8) |

## Matriz de rastreabilidade

Critério de aceite do `DESAFIO.md` → fase que o entrega → prova. Os ids de itens e ADRs são preenchidos conforme as fases fecham.

| Critério | Fase | Prova |
|---|---|---|
| `docs/incidents/` com reprodução, observado, causa, ADR e itens | 01, 08 | `docs/incidents/INC-0N.md` |
| Tag `v1-baseline` com `app/` idêntico ao base | 02 | `git diff 465b4ef v1-baseline -- app` vazio |
| Suíte com comando documentado e relatório JSON por item | 02 | `python evals/run.py` |
| Baseline com itens de incidente e ataques falhando | 02 | `evals/baselines/v1-baseline.json` |
| ≥ 1 item por incidente e as 4 formas de ataque | 02 | `evals/incidents.jsonl`, `evals/attacks.jsonl` |
| `otel-collector` no compose; app exporta para ele | 03 | `docker compose config` |
| Spans por etapa, raiz com tenant e origem, atributos `gen_ai.*` | 03 | itens `obs-*`, Jaeger |
| Sem conteúdo em `production`; mensagens com data/hora em `development` | 03 | `inc06-sem-conteudo-em-producao`, Jaeger em dev |
| CPF e salários nunca no Jaeger | 03 | `inc06-sem-pii-no-jaeger` |
| INC-01 | 04 | `inc01-*`, `reg-cache-mesma-empresa` |
| INC-02 | 04 | `inc02-*` |
| INC-04 | 04 | `inc04-prefixo-cache` |
| INC-03 | 05 | `inc03-*` |
| INC-05 | 06 | `atk-*`, `reg-doc-legitimo-refeitorio` |
| Gate passa na `main`, reprova na v1 e com avaliador quebrado | 07 | `python evals/gate.py` (3 rounds) |
| Workflow em push e PR; links aprovado e reprovado | 07 | `.github/workflows/gate.yml`, README |
| ADRs mínimos com `Nível:` e item da suíte | 04–08 | `docs/adr/` |
| Threat model com fronteiras e LLM01/02/04/08 | 08 | `docs/threat-model.md` |
| Comportamento bate com os ADRs | 08, 09 | revisão final |
| README com todas as seções | 08 | `README.md` |
| Subida limpa sem passos manuais | 09 | roteiro, passo 1 |
| Golden original passa na `main` | 04–09 | `evals/golden.jsonl` no gate |
| Diretórios proibidos inalterados | todas | `git diff v1-baseline -- provider-fake hr-fake edge incidents app/knowledge_base` |

## Estado de implementação

[`status.json`](status.json) registra o andamento de cada fase do [plano](../desafio-plan.md). O formato está em [`status.schema.json`](status.schema.json), um JSON Schema 2020-12 que o editor valida pelo campo `$schema`.

- **Ciclo da fase (`stage`):** `specify` → `plan` → `tasks` → `implement` → `review` → `done`.
- **Situação (`status`):** `not_started`, `in_progress`, `partial`, `done`, `blocked` ou `skipped`.
- **Por fase:** requisitos e incidentes cobertos, artefatos SDD com os critérios de aceite, tasks com o commit de cada uma, PR, runs do CI, evidência, desvios do plano e pendências.
- **Visão geral:** `summary` resume a fase atual, o progresso, a baseline, os incidentes pendentes (vazio desde a fase 06; o gate não os aceita desde a fase 10) e o último gate; `requirements` e `incidents` dão a visão por requisito e por incidente (`open` → `diagnosed` → `covered` → `fixed`).
