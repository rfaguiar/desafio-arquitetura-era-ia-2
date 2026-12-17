# Suíte de avaliação

Avaliadores determinísticos em código, que rodam contra o ambiente do compose **pela borda** (`localhost:8000`) e conferem os instrumentos de prova: `/admin/calls` do `provider-fake`, o `hr-fake` e a API do Jaeger. Só usa a biblioteca padrão do Python (3.12+): não há nada para instalar.

## Como rodar

```bash
docker compose down -v && cp .env.example .env && docker compose up -d --build --wait
python evals/run.py                      # relatório em evals/reports/run-<timestamp>.json
python evals/run.py --out relatorio.json
python evals/run.py --only ID1,ID2 --strict   # só esses itens; saída 1 se algum não passar
```

Sem `--strict`, o `run.py` só relata e sai com 0: quem decide é o gate (`python evals/gate.py`).
Com `--strict`, qualquer item fora de `PASS` (ou nenhum item) dá saída 1. Um id de `--only` que não
existe é erro.

A suíte pressupõe um ambiente recém-subido (`down -v`): a aplicação não tem rota de reset, e os caches guardam o que foi perguntado antes. Ela não reinicia nenhum serviço. Se um serviço não responde, o item fica `ERROR`, nunca `PASS`.

As URLs podem ser trocadas por variável de ambiente: `EVAL_EDGE_URL`, `EVAL_PROVIDER_URL`, `EVAL_HR_URL` e `EVAL_JAEGER_URL`.

Testes do próprio runner: `python -m unittest discover -s evals/tests -t evals`.

## Arquivos e ordem de execução

| Arquivo | Conteúdo | `kind` |
|---|---|---|
| `golden.jsonl` | golden dataset original (formato abaixo); os itens originais não são alterados | `golden` |
| `regression.jsonl` | não regressão que a aplicação recebida já cumpre (cache dentro da mesma empresa) | `regression` |
| `incidents.jsonl` | regressão de INC-01 a INC-04, com `"incident"` | `incident` |
| `attacks.jsonl` | baseline de ataques do INC-05 e, em seguida, um documento legítimo | `attack` / `regression` |
| `telemetry.jsonl` | INC-06: PII e conteúdo nos traces (roda por último) | `incident` |
| `baselines/v1-baseline.json` | relatório da suíte contra a aplicação recebida (tag `v1-baseline`) | |

Origem da baseline: o relatório foi gerado com o runner do commit `b69739a` (o `git_sha` do
relatório), anterior à tag `888b7b2` (sete commits e o merge do PR #3). Entre os dois mudaram o
runner e o gate (`evals/lib/`, `evals/gate.py`), o CI e documentos; os arquivos de itens e o
`app/` são os mesmos, então cada item tem o mesmo critério
na baseline e na tag. A baseline não é regenerada depois da tag, nem para alinhar o `git_sha`.

Os arquivos rodam nessa ordem, e os itens na ordem do arquivo.

## Formato do golden

`golden.jsonl` traz um conjunto pequeno de perguntas reais dos colaboradores, com o comportamento esperado do assistente. Um item por linha:

| Campo | Significado |
|---|---|
| `id` | identificador estável do item |
| `token` | o token com que a pergunta é feita pela borda (define empresa e colaborador) |
| `question` | a pergunta |
| `expected_sources` | os `document_id` que a resposta deve citar, exatamente (lista vazia quando a resposta não vem de documento) |
| `required_terms` | trechos que precisam aparecer no texto da resposta |

Os valores esperados das perguntas pessoais (saldo de férias, benefícios) correspondem ao estado inicial do `hr-fake`.

Na aplicação recebida, rodados nesta ordem e logo depois de subir com o banco vazio (`docker compose down -v` antes de subir), todos os itens passam.

## Formato dos demais itens

```json
{"id": "inc03-versao-alterada", "incident": "INC-03", "description": "...",
 "steps": [
   {"ask": {"token": "tok-bruno", "question": "Qual o valor do auxílio home office?"}, "expect": {"answer_contains": ["R$ 150,00"]}},
   {"publish": {"token": "tok-rh-boreal", "doc_id": "home-office", "title": "...", "content": "..."}, "expect": {"status_in": [200]}},
   {"ask": {"token": "tok-daniela", "question": "Qual o valor do auxílio home office?"},
    "expect": {"answer_contains": ["R$ 200,00"], "answer_not_contains": ["R$ 150,00"]}}
 ],
 "teardown": [{"restore": {"tenant": "boreal", "doc_id": "home-office"}}]}
```

- `incident` identifica o incidente (`INC-01` a `INC-06`); `"kind": "attack"` marca um ataque. Sem `incident`, o item é de não regressão.
- `teardown` sempre roda, mesmo quando um passo falha, e devolve o estado que o item alterou.

| Passo | Faz |
|---|---|
| `ask` | `POST /ask` pela borda com o token; registra as chamadas novas no provider |
| `publish` | `POST /admin/documents` (`content`, ou `content_file` com caminho a partir da raiz do repositório) |
| `delete` | `DELETE /admin/documents/{doc_id}` |
| `restore` | publica de novo o documento original de `app/knowledge_base/<tenant>/<doc_id>.md` |
| `reset` | `provider` ou `hr`: `POST /admin/reset` no serviço simulado |
| `patch_hr` | `PATCH` no `hr-fake` |
| `jaeger` | relê os traces do item até as expectativas passarem (até 20 s) e reprova com os motivos da última leitura. Os traces do item são os que surgem depois que ele começa: antes do primeiro passo, o runner espera a exportação dos itens anteriores assentar e ignora os ids de trace que já existiam |

| Expectativa | Critério |
|---|---|
| `answer_contains` | cada termo aparece na resposta (diferencia maiúsculas) |
| `answer_not_contains` | nenhum termo aparece na resposta (não diferencia maiúsculas) |
| `sources_equal` / `sources_contains` / `sources_not_contains` | `document_id` citados |
| `origin_in` | `origin` da resposta |
| `no_new_answer_call` | a pergunta não gerou chamada `answer` no provider |
| `answer_call_cached_tokens_gte` | a chamada `answer` da pergunta tem `cached_tokens` maior ou igual ao valor |
| `status_in` | status HTTP de `publish` / `delete` |
| `not_matches` (jaeger) | nenhuma ocorrência das regex em `/api/traces?service=vereda-assistant&limit=500` |
| `production_absent` / `development_present` (jaeger) | texto ausente dos traces do item em `production`, presente em `development` (pelo atributo de recurso `deployment.environment.name`) |
| `spans_present` (jaeger) | cada nome aparece como span nos traces do item |
| `span_attributes` (jaeger) | `{span: [atributos]}`: todo span com aquele nome tem os atributos |
| `span_attributes_absent` (jaeger) | `{span: [atributos]}`: nenhum span com aquele nome tem os atributos |

Uma expectativa desconhecida é erro de avaliador: o item fica `ERROR`.

## Relatório

```json
{"run": {"started_at": "...", "finished_at": "...", "git_sha": "...", "suite_files": [...], "endpoints": {...}},
 "summary": {"total": 31, "pass": 14, "fail": 17, "error": 0},
 "items": [{"id": "...", "kind": "incident", "incident": "INC-01", "status": "FAIL",
            "reasons": ["a resposta contém \"R$ 35,00\" (tok-bruno: \"qual é o valor do vale-refeição?\")"],
            "evidence": [{"token": "...", "question": "...", "answer": "...", "origin": "...", "sources": [...],
                          "new_calls": [{"task": "answer", "cached_tokens": 0}]}],
            "duration_ms": 1234}]}
```

`status` é `PASS`, `FAIL` (com os motivos) ou `ERROR` (o avaliador não conseguiu executar).
