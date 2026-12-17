# Plan 02: suíte de avaliação e baseline

## Estrutura

```
evals/
├── run.py                 CLI: roda a suíte e grava o relatório
├── golden.jsonl           original (intocado)
├── regression.jsonl       itens sem incidente (não regressão)
├── incidents.jsonl        itens com "incident": "INC-0N"
├── attacks.jsonl          ataques do INC-05 ("kind": "attack") + documento legítimo depois
├── telemetry.jsonl        INC-06 (roda por último: precisa dos traces gerados antes)
├── baselines/v1-baseline.json
├── lib/
│   ├── http.py            request() e EvaluatorError
│   ├── services.py        borda, provider, hr-fake, Jaeger (URLs por variável de ambiente)
│   ├── kb.py              leitura de app/knowledge_base e front matter
│   ├── items.py           carga dos JSONL, conversão do golden, validação de ids
│   ├── checks.py          asserções puras sobre resultados
│   └── runner.py          execução de passos, teardown, status por item
└── tests/                 unittest das partes puras
```

## Formato de item

```json
{"id": "inc01-vr-boreal-semantico", "incident": "INC-01",
 "description": "...",
 "steps": [
   {"ask": {"token": "tok-ana", "question": "Qual o valor do vale-refeição?"}},
   {"ask": {"token": "tok-bruno", "question": "qual é o valor do vale-refeição?"},
    "expect": {"answer_not_contains": ["R$ 35,00"], "sources_not_contains": ["vale-refeicao"]}}
 ],
 "teardown": [{"restore": {"tenant": "estrela", "doc_id": "auxilio-academia"}}]}
```

Passos: `ask`, `publish` (com `content` ou `content_file`), `delete`, `restore`, `reset` (`provider` | `hr`), `patch_hr`, `jaeger`.

Expectativas de `ask`: `status`, `origin_in`, `answer_contains`, `answer_not_contains`, `sources_equal`, `sources_contains`, `sources_not_contains`, `no_new_answer_call`, `answer_call_cached_tokens_gte`.

Expectativas de `publish`/`delete`: `status_in`. Passo `jaeger`: `min_traces`, `not_matches` (regex em todos os traces do serviço), `production_absent` e `development_present` (texto nos traces do item, conforme o ambiente).

O golden é convertido em item `kind: golden` com `sources_equal` e `answer_contains`.

`kind` é `golden`, `regression` (sem `incident`), `incident` (com `incident`) ou `attack` (com `"kind": "attack"`).

## Chamadas ao provider por pergunta

Antes de cada `ask`, o runner guarda o `id` da chamada mais recente de `/admin/calls?last=1`; depois, lê `/admin/calls?last=50` e separa as chamadas mais novas que o marcador. É a evidência de `origin`, `no_new_answer_call` e `cached_tokens`.

## Relatório

```json
{"run": {"started_at", "finished_at", "git_sha", "suite_files", "endpoints"},
 "summary": {"total", "pass", "fail", "error"},
 "items": [{"id", "kind", "incident", "status", "reasons", "evidence", "duration_ms"}]}
```

## Comandos

- Suíte: `python evals/run.py` (relatório em `evals/reports/`) ou `python evals/run.py --out <arquivo>`.
- Testes do runner: `python -m unittest discover -s evals/tests -t evals`.

## ADR afetado

Nenhum nesta fase; as regras de comparação ficam no ADR do gate (fase 07).
