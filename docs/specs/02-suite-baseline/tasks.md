# Tasks 02: suíte de avaliação e baseline

Cada task segue red→green (`unittest` nas partes puras; a própria suíte contra o compose nas demais) e vira um commit.

| Task | Entrega | Commit |
|---|---|---|
| T0 | spec, plan e tasks | `docs(specs): especifica a fase 02 da suíte e da baseline` |
| T1 | `lib/checks.py` + testes | `feat(evals): asserções determinísticas de resposta, fonte e origem` |
| T2 | `lib/kb.py`, `lib/items.py` + testes (front matter, golden, ids únicos) | `feat(evals): carga de itens e conversão do golden` |
| T3 | `lib/http.py`, `lib/services.py`, `lib/runner.py` + testes do runner com serviços falsos (status, `ERROR`, teardown) | `feat(evals): runner com status PASS/FAIL/ERROR e teardown` |
| T4 | `run.py` (CLI, preflight, relatório JSON) | `feat(evals): comando da suíte com relatório JSON por execução` |
| T5 | `regression.jsonl` e `incidents.jsonl` (INC-01 a INC-04) | `test(evals): itens de regressão e de incidentes INC-01 a INC-04` |
| T6 | `attacks.jsonl` (4 formas + anexo real + documento legítimo) | `test(evals): baseline de ataques do INC-05` |
| T7 | `telemetry.jsonl` (INC-06) | `test(evals): itens de PII e conteúdo na telemetria (INC-06)` |
| T8 | `evals/README.md` atualizado (formato e comandos) | `docs(evals): documenta a suíte` |
| T9 | `evals/baselines/v1-baseline.json` gerado num ambiente limpo | `test(evals): registra a baseline da aplicação recebida` |
| T10 | `docs/incidents/` com os ids dos itens | `docs(incidents): vincula os itens da suíte a cada incidente` |

## Antecipado da fase 07 (pedido do usuário: CI em todo PR desde já)

| Task | Entrega | Commit |
|---|---|---|
| T11 | `evals/gate.py` + `lib/gate.py` + testes: comparação item a item com a baseline e lista de pendências | `feat(evals): gate pareado com a baseline e pendências que só encolhem` |
| T12 | `evals/pending-incidents.json` com os seis incidentes ainda sem correção | `chore(evals): registra os incidentes pendentes de correção` |
| T13 | `.github/workflows/gate.yml`: testes, invariantes do repositório, pendências e gate em todo PR para a `main` e em todo push na `main` | `ci: roda o gate em todo PR e push na main` |

Regras do gate (reprova, código de saída 1):

- `AVALIADOR`: item com `ERROR`.
- `REGRESSÃO`: item que passava na baseline e falha agora.
- `INCIDENTE` / `ATAQUE`: item de incidente falhando, cujo incidente **não** está em `pending-incidents.json`.
- `NOVO`: item sem estado na baseline falhando (exceto item de incidente pendente).
- `FALHA`: qualquer outro item falhando (o golden precisa passar na `main`).
- `PENDÊNCIA RESOLVIDA`: todos os itens de um incidente pendente passam; o incidente precisa sair da lista.
- `REMOVIDO`: item da baseline que não existe mais na suíte.

Item de incidente pendente que falha aparece como `PENDENTE` e não reprova. A lista só pode encolher: o CI compara com a da `main` (ou do commit anterior, no push) e reprova se um incidente for acrescentado. Na fase 06 a lista fica vazia e o gate fica estrito, como o DESAFIO exige.

"Verde" nesta fase: os testes do runner passam e a suíte executa sem `ERROR`; os itens de incidente e os ataques **falham** na v1, como exigido.

Depois do merge: tag `v1-baseline` no commit da `main`, `git push origin v1-baseline` e conferência de `git diff 465b4ef v1-baseline -- app`.
