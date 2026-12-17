# Plan 03: Collector, spans por etapa e política de captura

## Componentes

```
app (OTLP/HTTP :4318) ──► otel-collector ──(OTLP/gRPC :4317)──► jaeger
                           memory_limiter → transform/redact-pii → batch
```

### `otel/collector.yaml`

- receiver `otlp` (gRPC 4317, HTTP 4318);
- `transform/redact-pii`: `replace_all_patterns` nos atributos de span e de evento: CPF (`\d{3}\.\d{3}\.\d{3}-\d{2}` → `***.***.***-**`) e valor depois de "salário" (`(?i)(sal[aá]rio[^\n]{0,40}?)R\$\s?[\d.]+,\d{2}` → `${1}R$ [REDACTED]`);
- exporter `otlp/jaeger` (`jaeger:4317`, TLS desligado na rede interna);
- imagem `otel/opentelemetry-collector-contrib:0.120.0`.

### `compose.yaml`

- serviço `otel-collector` (config montada somente leitura), `depends_on: jaeger`;
- `app`: `APP_ENV: ${APP_ENV:-production}`, `OTEL_EXPORTER_OTLP_ENDPOINT: http://otel-collector:4318`, `depends_on: otel-collector`.

### Aplicação

| Arquivo | Mudança |
|---|---|
| `config.py` | `CAPTURE_CONTENT = APP_ENV == "development"`: o único ponto de decisão |
| `telemetry.py` | `set_content(span, key, value)`: grava conteúdo só quando `CAPTURE_CONTENT` |
| `llm.py` | span `chat <modelo>` com `gen_ai.operation.name`, `gen_ai.provider.name`, `gen_ai.request.model`, `gen_ai.response.model`, `gen_ai.usage.input_tokens`, `gen_ai.usage.output_tokens`, `gen_ai.usage.cache_read.input_tokens`; em development, `gen_ai.input.messages` e `gen_ai.output.messages`. Span `embeddings <modelo>` com o uso de tokens |
| `main.py` | raiz `ask` com `app.tenant_id`, `app.origin`, `app.personal`; spans `cache.exact.lookup`, `cache.semantic.lookup`, `hr.get_employee`, `retrieval.search`, `cache.store`; pergunta e resposta só via `set_content`; sem `app.employee_id` |
| `prompt.py` | `employee_block` inclui CPF e salário só quando a pergunta cita "CPF" ou "salário" |

### Suíte

- `checks.check_jaeger` ganha `spans_present`, `root_attributes` e `span_attributes`;
- itens novos (pós-tag) `obs-spans-por-etapa` e `obs-genai-atributos` em `telemetry.jsonl`;
- `INC-06` sai de `evals/pending-incidents.json`.

### CI

O job `checks` instala `app/requirements.txt` para rodar `app/tests`.

## ADR

`docs/adr/0005-telemetria-captura-por-ambiente-e-redacao-no-collector.md` (Nível: corporativa).
