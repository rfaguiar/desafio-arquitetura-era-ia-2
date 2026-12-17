# Tasks 10: correção dos achados da auditoria

| Task | Red | Green | Commit |
|---|---|---|---|
| T0 | | spec, plan e tasks; F10 aberta no status | `docs(specs): especifica a fase 10 de correção dos achados` |
| T1 | teste do `/ask` e item `obs-spans-pergunta-pessoal` exigem spans de cache na pergunta pessoal | spans com `app.cache.skipped` | `fix(telemetry): span de cache também na pergunta pessoal` |
| T2 | | gatilhos sem filtro de branch | `ci(gate): roda em todo push e pull request` |
| T3 | `test_collector_config` com `salary` e remuneração | regex do Collector | `fix(otel): redige salário sem a palavra salário por perto` |
| T4 | `test_collector_config` com recurso, nome e status | instruções nos novos contextos | `fix(otel): redige PII no recurso, no nome e no status do span` |
| T5 | testes de frases legítimas aceitas | regras da política | `fix(policy): aceita frases legítimas de RH sem perder os ataques` |
| T6 | | ADR 0004 | `docs(adr): corrige o que o ADR 0004 diz sobre e-mail` |
| T7 | `test_gate` sem pendências | gate sem `PENDENTE` | `refactor(gate): remove a lista de pendências` |
| T8 | | permalinks | `docs(incidents): causa aponta para o código recebido` |
| T9 | testes de `--only` e `--strict` | runner e workflow | `ci(gate): confere o INC-06 em development no CI` |
| T10 | teste de traces de item anterior | runner com ids de trace | `fix(evals): traces do item são só os gerados por ele` |
| T11 | teste do default | `config.py` | `fix(config): endpoint OTLP padrão é o Collector` |
| T12 | | README e `evals/README.md` | `docs(readme): run aprovada atual e origem da baseline` |
| T13 | | status | `docs(specs): registra a conclusão da fase 10` |
