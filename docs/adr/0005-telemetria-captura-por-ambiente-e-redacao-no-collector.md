# 0005. Decidir a captura de conteúdo pelo ambiente e redigir PII no Collector

- Status: aceita
- Data: 2026-12-17
- Nível: corporativa
- Incidente: INC-06
- Itens da suíte: `inc06-sem-pii-no-jaeger`, `inc06-sem-conteudo-em-producao`, `obs-spans-por-etapa`, `obs-genai-atributos`, `obs-spans-pergunta-pessoal`

## Contexto

Na v1, a aplicação exportava direto para o Jaeger um único span `ask`. Esse span carregava
`app.question`, `app.answer` e `app.prompt`, e o prompt trazia o bloco do colaborador com CPF e
salário vindos do `hr-fake`. Isso valia para qualquer pergunta pessoal, mesmo uma sobre férias,
e com `APP_ENV=production`. No ambiente recém-subido, a busca por CPF nos traces achou 2
ocorrências e a busca pela pergunta achou 4 (`docs/incidents/INC-06.md`).

Ao mesmo tempo, o time precisa ver no desenvolvimento o que foi enviado ao modelo, inclusive a
data e a hora. O span único também não mostrava onde a latência e o custo de cada pergunta se
concentravam.

## Opções consideradas

1. Só a aplicação decide o que vai para o trace (sem Collector).
2. Só o Collector filtra: a aplicação manda tudo e ele apaga os atributos de conteúdo em
   production.
3. Dividir as responsabilidades em três camadas:
   - a aplicação decide a captura pelo ambiente, num ponto só;
   - o prompt só leva o dado pessoal que a pergunta pede;
   - o Collector redige CPF e salário em qualquer ambiente.

## Decisão

Opção 3. Cada camada cobre a falha da outra:

- **Captura por ambiente, num ponto só.** `config.CAPTURE_CONTENT` vale `True` só com
  `APP_ENV=development`. Todo conteúdo passa por `telemetry.set_content`, que não grava nada
  quando a captura está desligada. Os atributos de conteúdo são `app.question`, `app.answer`,
  `gen_ai.input.messages` e `gen_ai.output.messages`. O `compose.yaml` interpola
  `APP_ENV: ${APP_ENV:-production}`, porque `environment:` tem precedência sobre o `env_file`.
- **Minimização.** `prompt.employee_block` só inclui o CPF quando a pergunta cita "cpf", e o
  salário quando cita "salário" ou "salario". O dado que não entra no prompt não chega ao
  provider nem ao trace, em nenhum ambiente.
- **Redação no Collector.** O `otel/collector.yaml` fica entre a aplicação e o Jaeger. O
  processor `transform/redact-pii` aplica OTTL `replace_all_patterns` aos atributos de span, de
  evento e de recurso, e `replace_pattern` ao nome do span e à mensagem de status (onde cai o
  texto de uma exceção):
  - o CPF, com ou sem pontuação, vira `***.***.***-**`;
  - um valor monetário, com ou sem `R$`, até 40 caracteres depois de "salário", "salary" (o
    campo da ficha do `hr-fake`, se alguém capturar a ficha crua) ou "remuneração" vira
    `[REDACTED]`. A regra é testada em `evals/tests/test_collector_config.py`.

  É a barreira que vale também para o development e para o conteúdo que alguém capturar por
  engano no futuro. A aplicação não tem outro caminho até o Jaeger. O processor usa
  `error_mode: propagate`: se uma instrução falhar, o lote é descartado em vez de seguir sem
  redação.

Com a opção 2, o conteúdo pessoal sairia da aplicação para depois ser apagado, e a política
ficaria dividida entre dois lugares. A opção 1 não protege o development, onde as mensagens
precisam aparecer.

Os spans seguem uma etapa por span:
- `cache.exact.lookup` (na pergunta pessoal, que não lê o cache, o span existe com `app.cache.skipped=personal`);
- `embeddings text-embedding-fake`;
- `cache.semantic.lookup` (idem);
- `hr.get_employee`;
- `retrieval.search`, com a contagem e os `doc_id`;
- `chat gpt-fake-large`;
- `cache.store`.

A raiz `ask` leva `app.tenant_id`, `app.origin` e `app.personal`, sem o id do colaborador.

O span de chat segue as GenAI semconv:
- `gen_ai.operation.name` e `gen_ai.provider.name`;
- `gen_ai.request.model` e `gen_ai.response.model`;
- `gen_ai.usage.input_tokens` e `gen_ai.usage.output_tokens`;
- `gen_ai.usage.cache_read.input_tokens`, a evidência do cache de prefixo (INC-04).

## Consequências

- O que fica melhor:
  - em production, o trace mostra etapas, origem e tokens, sem conteúdo;
  - em development, mostra as mensagens com a data e a hora, com CPF e salário redigidos;
  - o provider também deixa de receber CPF e salário sem necessidade.
- O que fica pior: há mais um serviço no compose. A imagem do Collector é distroless e não tem
  healthcheck: um erro de configuração derruba o container, e o motivo fica em
  `docker compose logs otel-collector`.
- **Risco residual:**
  - a redação é por padrão. Um valor de salário sem nenhum rótulo por perto ("salário",
    "salary", "remuneração") passa pelo Collector. Redigir todo valor em reais apagaria também os valores dos benefícios, que o
    development precisa ver;
  - a minimização e a captura desligada em production reduzem essa exposição;
  - a suíte procura os quatro salários e o CPF formatado em todos os traces.
- **A vigiar:** o Jaeger guarda os traces em memória. O que foi capturado em development continua
  lá depois de voltar para production, já redigido.

## Evidência

```bash
docker compose config | grep -A3 'OTEL_EXPORTER_OTLP_ENDPOINT'      # http://otel-collector:4318
curl -s "localhost:16686/api/traces?service=vereda-assistant&limit=500" \
  | grep -oE '[0-9]{3}\.[0-9]{3}\.[0-9]{3}-[0-9]{2}' | wc -l         # 0
python evals/gate.py   # inc06-*, obs-spans-por-etapa e obs-genai-atributos: PASS
```

Em development (`APP_ENV=development docker compose up -d --wait app`, ou no PowerShell
`$env:APP_ENV="development"; docker compose up -d --wait app`), o span `chat gpt-fake-large`
traz `gen_ai.input.messages` com `Data e hora atual`, além de `CPF: ***.***.***-**` e
`Salário: [REDACTED]`. A suíte passou nos dois ambientes. Desde a fase 10, o CI confere isso a
cada execução: depois do gate, sobe a aplicação em development e roda com `--strict` os itens
`inc06-sem-pii-no-jaeger`, `inc06-sem-conteudo-em-producao` e `obs-spans-pergunta-pessoal`.
