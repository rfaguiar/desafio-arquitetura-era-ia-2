# Tasks 03: Collector, spans por etapa e política de captura

| Task | Red | Green | Commit |
|---|---|---|---|
| T0 | | spec, plan e tasks | `docs(specs): especifica a fase 03 de telemetria` |
| T1 | `inc06-sem-pii-no-jaeger` falha (baseline) | `otel/collector.yaml` + compose: app → Collector → Jaeger, redação de CPF e salário | `feat(otel): Collector entre a aplicação e o Jaeger com redação de CPF e salário (INC-06)` |
| T2 | teste unitário: em production `set_content` não grava; em development grava | `config.CAPTURE_CONTENT` + `telemetry.set_content` | `feat(telemetry): captura de conteúdo decidida pelo ambiente (INC-06)` |
| T3 | teste unitário: span de chat com os atributos `gen_ai.*` e conteúdo só em development | spans `chat` e `embeddings` em `llm.py` | `feat(telemetry): span da chamada ao modelo segundo as GenAI semconv` |
| T4 | testes de `check_jaeger` para spans e atributos; itens `obs-*` falham | spans por etapa em `main.py`; checks novos; itens `obs-*` | `feat(telemetry): um span por etapa do /ask` |
| T5 | teste unitário: bloco do colaborador sem CPF e salário numa pergunta de férias | minimização em `prompt.employee_block` | `fix(prompt): CPF e salário só entram no contexto quando perguntados (INC-06)` |
| T6 | gate reprova com `PENDÊNCIA RESOLVIDA: INC-06` | remove INC-06 de `pending-incidents.json` | `chore(evals): INC-06 corrigido` |
| T7 | | ADR 0005, `docs/incidents/INC-06.md` (correção), CI instala as dependências da app | `docs(adr): política de telemetria (INC-06)` |

Verde de cada step: `app/tests` e `evals/tests` passam; a suíte não mostra `REGRESSÃO`.
