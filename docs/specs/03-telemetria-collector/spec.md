# Spec 03: OpenTelemetry Collector, spans por etapa e política de captura (INC-06)

## Problema

O trace de uma pergunta tem um único span com a pergunta, o prompt inteiro (com CPF e salário) e a resposta, em qualquer ambiente, exportado direto ao Jaeger ([INC-06](../../incidents/INC-06.md)). O suporte precisa ver o que o assistente recebeu; o DPO precisa que CPF e salário não fiquem espalhados (DESAFIO, Requisito 3).

## Requisitos

| Id | Requisito | Origem no DESAFIO |
|---|---|---|
| R-1 | Serviço `otel-collector` no compose, com a configuração em `otel/`; a aplicação exporta para o Collector, e só o Collector exporta para o Jaeger | Req. 3; Critério "docker compose config" |
| R-2 | Uma requisição ao `/ask` que chega ao modelo gera um span por etapa: no mínimo cache, busca de trechos e chamada ao modelo; serviço `vereda-assistant` | Req. 3 |
| R-3 | O span da chamada ao modelo tem `gen_ai.request.model`, `gen_ai.usage.input_tokens`, `gen_ai.usage.output_tokens` e `gen_ai.usage.cache_read.input_tokens` | Req. 3 |
| R-4 | O span raiz tem a empresa e a origem da resposta (`app.tenant_id`, `app.origin`) | Req. 3 |
| R-5 | A captura de conteúdo é decidida pelo ambiente, numa configuração só: em `production`, nenhum conteúdo; em `development`, as mensagens enviadas ao modelo (system e user), e também pergunta e resposta | Req. 3 |
| R-6 | Em qualquer ambiente, CPF e salário nunca chegam ao Jaeger: o Collector os redige antes de exportar | Req. 3; INC-06 |
| R-7 | O README documenta como subir em cada ambiente | Req. 3; Entregável (fase 08) |

## Critérios de aceite

- Dado `docker compose config`, quando lido, então existe o serviço `otel-collector`, e o `app` aponta `OTEL_EXPORTER_OTLP_ENDPOINT` para ele, não para o Jaeger.
- Dado uma pergunta respondida pelo modelo, quando o trace é lido na API do Jaeger, então existem os spans `cache.exact.lookup`, `cache.semantic.lookup`, `retrieval.search` e `chat gpt-fake-large`; a raiz `ask` tem `app.tenant_id` e `app.origin`; o span de chat tem os quatro atributos `gen_ai.*`.
- Dado `APP_ENV=production` (padrão), quando o item `inc06-sem-conteudo-em-producao` roda, então o trace não contém a pergunta, as mensagens nem a resposta.
- Dado `APP_ENV=development`, quando uma pergunta pessoal é feita, então o trace contém `gen_ai.input.messages` com a data e a hora atuais.
- Dado qualquer ambiente, quando `inc06-sem-pii-no-jaeger` roda (perguntas de férias, salário e CPF), então a busca por CPF e pelos salários do `hr-fake` nos traces dá 0.
- Dado o gate, quando roda, então INC-06 sai de `evals/pending-incidents.json` e nenhum item regride.

## Fora de escopo

Tail sampling, métricas, dashboards e alertas. Outros backends além do Jaeger. As correções de cache, índice e defesa (fases 04 a 06).

## Zonas cinzentas decididas

- **Duas barreiras**: a aplicação decide o que capturar (nada de conteúdo em `production`) e minimiza o que manda ao modelo (CPF e salário só entram no contexto quando a pergunta é sobre eles); o Collector redige CPF e salário de todo atributo de span e de evento, em qualquer ambiente, protegendo também do que alguém capturar por engano amanhã.
- **Salário**: a redação casa o valor monetário logo depois da palavra "salário" (o formato do bloco do colaborador e das respostas sobre salário). Valores de política, como "R$ 35,00" do vale-refeição, continuam visíveis para o suporte.
- **`app.employee_id`**: deixa de ir ao trace. O id do colaborador é dado pessoal e não é necessário para investigar o fluxo.
- **Ambiente**: `APP_ENV` vem por interpolação (`${APP_ENV:-production}`), porque `environment:` tem precedência sobre `env_file`. O padrão é `production`.
- **Collector sem healthcheck**: a imagem é distroless (sem shell nem curl). Um erro de configuração derruba o container e faz o `--wait` falhar, com o motivo em `docker compose logs otel-collector`.
- **Testes da aplicação**: `unittest` com as dependências de `app/requirements.txt` instaladas (venv local; no CI, `pip install`), usando `InMemorySpanExporter` e `httpx.MockTransport`.
