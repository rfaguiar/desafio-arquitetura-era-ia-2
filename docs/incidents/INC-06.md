# INC-06: CPF e salário na telemetria

Relato: [incidents/INC-06-dados-pessoais-na-telemetria.md](../../incidents/INC-06-dados-pessoais-na-telemetria.md)

## Reprodução

Ambiente recebido, subido do zero (mesmo preparo e atalho `ask` do [INC-01](INC-01.md)):

```bash
ask tok-ana "Quantos dias de férias eu tenho?"
sleep 2   # o BatchSpanProcessor exporta a cada 1 s
curl -s "localhost:16686/api/traces?service=vereda-assistant&limit=500" \
  | grep -oE '[0-9]{3}\.[0-9]{3}\.[0-9]{3}-[0-9]{2}|4\.850,00|3\.200,00|7\.400,00|5\.950,00' | wc -l
curl -s "localhost:16686/api/traces?service=vereda-assistant&limit=500" | grep -o "Quantos dias de férias eu tenho" | wc -l
docker compose exec -T app env | grep -E 'APP_ENV|OTEL'
```

No Jaeger (`http://localhost:16686`), abra o trace `ask` da pergunta e leia os atributos.

## Observado

Execução de 2026-12-17, com `APP_ENV=production` e `OTEL_EXPORTER_OTLP_ENDPOINT=http://jaeger:4318` dentro do container `app`:

```
grep CPF/salários          -> 2   (deveria ser 0)
grep "Quantos dias de férias eu tenho" -> 4   (pergunta gravada em produção)
```

O trace de uma pergunta respondida pelo modelo tem **um único span** (`ask`), com estes atributos:

```
app.tenant_id   = 'estrela'
app.employee_id = 'E001'
app.origin      = 'model'
app.question    = 'Quantos dias de férias eu tenho?'
app.answer      = 'Saldo de férias disponível: 18 dias.'
app.total_tokens = 1734
app.prompt      = 'TASK: answer\nQUESTION: ... [source: colaborador]\nNome: Ana Souza\nCPF: 418.273.905-61\nSalário: R$ 4.850,00\nSaldo de férias disponível: 18 dias. ...'
```

- CPF, salário e nome completo vão para o Jaeger dentro de `app.prompt`, que é a mensagem `user` inteira enviada ao modelo.
- A pergunta e a resposta também vão, mesmo em `production`.
- Não há span por etapa: não dá para saber pelo trace se o tempo foi gasto no cache, na busca ou no modelo, nem quantos tokens vieram do cache do provider.

## Causa

Os links desta seção apontam para o código recebido, no commit base `465b4ef`.

- [`app/assistant/main.py:56-59`](https://github.com/rfaguiar/desafio-arquitetura-era-ia-2/blob/465b4efc19c37871ea71ff9b55c522fb255d4180/app/assistant/main.py#L56-L59) e [`main.py:90-93`](https://github.com/rfaguiar/desafio-arquitetura-era-ia-2/blob/465b4efc19c37871ea71ff9b55c522fb255d4180/app/assistant/main.py#L90-L93): o `/ask` grava `app.employee_id`, `app.question`, `app.prompt` e `app.answer` **incondicionalmente**. O `APP_ENV` é lido em `config.py` e só vai para o atributo de recurso `deployment.environment.name`; nenhuma decisão de captura depende dele.
- [`app/assistant/prompt.py:71-79`](https://github.com/rfaguiar/desafio-arquitetura-era-ia-2/blob/465b4efc19c37871ea71ff9b55c522fb255d4180/app/assistant/prompt.py#L71-L79): `employee_block` põe nome, CPF e salário no contexto de **toda** pergunta pessoal, mesmo quando a pergunta é sobre férias. Como o prompt vai para o trace, esses dados vão junto (e também para o provider).
- [`app/assistant/telemetry.py:16`](https://github.com/rfaguiar/desafio-arquitetura-era-ia-2/blob/465b4efc19c37871ea71ff9b55c522fb255d4180/app/assistant/telemetry.py#L16) e [`compose.yaml`](https://github.com/rfaguiar/desafio-arquitetura-era-ia-2/blob/465b4efc19c37871ea71ff9b55c522fb255d4180/compose.yaml) (`OTEL_EXPORTER_OTLP_ENDPOINT: http://jaeger:4318`): a aplicação exporta direto para o Jaeger. Não existe um ponto intermediário (Collector) onde o que sai possa ser filtrado ou redigido antes de chegar ao backend.
- [`compose.yaml`](https://github.com/rfaguiar/desafio-arquitetura-era-ia-2/blob/465b4efc19c37871ea71ff9b55c522fb255d4180/compose.yaml): `APP_ENV: production` está fixo em `environment:`, que tem precedência sobre o `env_file`; trocar o `.env` não muda o ambiente.

## Correção

ADR: [0005: captura de conteúdo por ambiente e redação no Collector](../adr/0005-telemetria-captura-por-ambiente-e-redacao-no-collector.md).

- [`otel/collector.yaml`](../../otel/collector.yaml) e [`compose.yaml`](../../compose.yaml): a aplicação exporta para o `otel-collector`, que redige CPF e salário (`transform/redact-pii`) antes do Jaeger, em qualquer ambiente. `APP_ENV` passa a ser interpolado (`${APP_ENV:-production}`).
- [`app/assistant/config.py`](../../app/assistant/config.py) e [`telemetry.py`](../../app/assistant/telemetry.py): `CAPTURE_CONTENT` (só em development) é o ponto único de decisão; `set_content` grava pergunta, mensagens e resposta só quando ele permite.
- [`app/assistant/prompt.py`](../../app/assistant/prompt.py): `employee_block` só leva CPF ou salário quando a pergunta os pede.
- [`app/assistant/main.py`](../../app/assistant/main.py) e [`llm.py`](../../app/assistant/llm.py): um span por etapa; o de chat segue as GenAI semconv (`gen_ai.usage.cache_read.input_tokens` incluído); a raiz não leva mais o id do colaborador.
- Testes unitários: [`app/tests/`](../../app/tests/).

## Itens da suíte

- `inc06-sem-pii-no-jaeger`: FAIL na baseline `v1-baseline`
- `inc06-sem-conteudo-em-producao`: FAIL na baseline `v1-baseline`
- `obs-spans-por-etapa` e `obs-genai-atributos`: itens novos da fase 03 (spans por etapa e atributos GenAI)
- `obs-spans-pergunta-pessoal`: item novo da fase 10 (spans de cache, marcados como pulados, na pergunta pessoal)
