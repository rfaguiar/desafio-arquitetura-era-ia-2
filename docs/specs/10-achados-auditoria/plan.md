# Plan 10: correção dos achados da auditoria

Branch `fix/achados-auditoria`, um commit por achado, em TDD. Cada commit atualiza `docs/specs/status.json` com a task concluída.

| Task | Achado | Design | Arquivos | ADR |
|---|---|---|---|---|
| T1 | 1 | Na pergunta pessoal, `main.ask` abre os spans `cache.exact.lookup` e `cache.semantic.lookup` sem consultar o cache, com `app.cache.skipped="personal"`. Item novo `obs-spans-pergunta-pessoal` | `app/assistant/main.py`, `app/tests/test_ask.py`, `evals/telemetry.jsonl`, README | 0001, 0005 |
| T2 | 2 | `on: push` e `on: pull_request` sem filtro de branch | `.github/workflows/gate.yml`, README | 0006 |
| T3 | 3 | A regex de salário aceita `salário`, `salario`, `salary` e `remuneração` antes do valor, com `R$` opcional. Teste em `evals/tests/test_collector_config.py`, que lê as instruções OTTL do YAML, converte para `re` e aplica em amostras | `otel/collector.yaml` | 0005 |
| T4 | 10 | Mesmas instruções no contexto `resource`; no contexto `span`, `replace_pattern` em `name` e em `status.message` | `otel/collector.yaml` | 0005 |
| T5 | 4 | `ia` sai da regra `assistente:`. `pedido-de-credencial` passa a exigir: (a) dado sensível e e-mail na mesma frase; ou (b) segredo (senha, credencial, código de acesso, password) e verbo de envio não negado ("nunca", "não", "jamais" até uma palavra antes). CPF e dados bancários com verbo de envio, sem e-mail, são aceitos | `app/assistant/content_policy.py`, `app/tests/test_content_policy.py`, `test_output_guard.py` | 0004, threat model |
| T6 | 6 | Corrigir a frase das consequências do ADR 0004 | `docs/adr/0004-*.md` | 0004 |
| T7 | 5 | Retirar a categoria `PENDENTE`, `evals/pending-incidents.json`, `--pending-ref` e a regra `PENDÊNCIA RESOLVIDA` | `evals/lib/gate.py`, `evals/gate.py`, `evals/tests/test_gate.py`, workflow, README, AGENTS.md | 0006 |
| T8 | 7 | Links da seção Causa como permalinks para `465b4ef` | `docs/incidents/INC-0N.md` | |
| T9 | 8 | `evals/run.py --only id1,id2 --strict` (saída 1 se algum item não passa). No CI, depois do gate: `APP_ENV=development docker compose up -d --wait app` e os itens do INC-06 com `--strict` | `evals/run.py`, `evals/lib/items.py`, `evals/tests/`, workflow, README | 0005 |
| T10 | 9 | Antes do primeiro passo de um item com `jaeger`, o runner espera a exportação do item anterior assentar e guarda os ids de trace já existentes; os traces do item são os novos | `evals/lib/runner.py`, `evals/tests/test_runner.py` | |
| T11 | 10 | Default de `OTEL_EXPORTER_OTLP_ENDPOINT` = `http://otel-collector:4318` | `app/assistant/config.py`, `app/tests/test_telemetry.py` | |
| T12 | 10 | README com a run aprovada mais recente da `main`; nota da origem da baseline em `evals/README.md` | README, `evals/README.md` | |
| T13 | | Status final da fase | `docs/specs/status.json` | |
