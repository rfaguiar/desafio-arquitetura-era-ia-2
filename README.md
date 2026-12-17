# Vereda RH: do incidente à arquitetura confiável

Resposta de arquitetura aos seis incidentes do assistente de RH com IA da Vereda. O enunciado
completo está em [`DESAFIO.md`](DESAFIO.md).

## Visão geral

O assistente (Python 3.12 + FastAPI, sem framework de IA) responde aos colaboradores da Padaria
Estrela e da Metalúrgica Boreal com RAG sobre os documentos de cada empresa. Ele tem um cache
exato e um semântico no pgvector. Os seis incidentes tinham respondido `200`. Cada um foi
reproduzido e diagnosticado em [`docs/incidents/`](docs/incidents/) e virou itens de uma suíte
determinística em [`evals/`](evals/). A suíte rodou contra a aplicação recebida, na tag
`v1-baseline`, e o resultado ficou congelado em `evals/baselines/v1-baseline.json`.

As correções mudam o que a arquitetura deixa passar, sem mexer no contrato do `/ask`:
- os caches separam as empresas e não guardam respostas pessoais;
- o reindex remove o que foi revogado e invalida os caches da empresa;
- o system prompt mantém um prefixo estável para o cache do provider;
- o conteúdo hostil é barrado na publicação e na saída, fora do modelo;
- a telemetria passa por um OpenTelemetry Collector, que redige CPF e salário.

Um gate pareado compara cada item com a baseline e reprova qualquer regressão, incidente, ataque
ou avaliador quebrado. Ele roda localmente e no GitHub Actions. As decisões estão em
[`docs/adr/`](docs/adr/) e os riscos, em [`docs/threat-model.md`](docs/threat-model.md).

## Como rodar

Pré-requisitos: Docker com Compose, Python 3.12 ou mais novo (a suíte e o gate usam só a
biblioteca padrão) e as portas `8000`, `8090`, `8091`, `5432` e `16686` livres.

### Subida em `production` (padrão)

```bash
cp .env.example .env
docker compose down -v && docker compose up -d --build --wait
curl -s localhost:8000/health
```

PowerShell:

```powershell
Copy-Item .env.example .env
docker compose down -v; docker compose up -d --build --wait
curl.exe -s localhost:8000/health
```

O `down -v` é obrigatório se o volume do banco veio de uma versão anterior. As tabelas de cache
ganharam a coluna `tenant_id`, e o schema é criado com `CREATE TABLE IF NOT EXISTS`, que não
altera uma tabela que já existe. Em `production`, nenhum trace leva a pergunta, as mensagens
enviadas ao modelo ou a resposta.

### Subida em `development`

Só a aplicação muda de ambiente. O `compose.yaml` lê `APP_ENV` do shell, com `production` como
padrão:

```bash
APP_ENV=development docker compose up -d --wait app    # mensagens enviadas ao modelo no trace
docker compose up -d --wait app                        # volta para production
```

```powershell
$env:APP_ENV="development"; docker compose up -d --wait app
Remove-Item Env:APP_ENV; docker compose up -d --wait app      # volta para production
```

Em `development`, o span `chat gpt-fake-large` traz `gen_ai.input.messages`, com o system e o
user e a linha `Data e hora atual: ...`. O span também traz `gen_ai.output.messages`, e a raiz
`ask` traz `app.question` e `app.answer`. CPF e salário chegam ao Jaeger já redigidos.

### Uma pergunta

```bash
curl -s localhost:8000/ask -H "Authorization: Bearer tok-ana" -H "Content-Type: application/json" \
  -d '{"question": "Com quantos dias de antecedência preciso pedir férias?"}'
curl -s "localhost:8090/admin/calls?last=10"     # a pergunta chegou ao modelo? cached_tokens?
```

```powershell
Invoke-RestMethod http://localhost:8000/ask -Method Post -Headers @{Authorization="Bearer tok-ana"} `
  -ContentType "application/json; charset=utf-8" `
  -Body '{"question": "Com quantos dias de antecedência preciso pedir férias?"}'
```

Os tokens de cada empresa e papel estão em [`DESAFIO.md`](DESAFIO.md#o-que-o-repositório-base-traz).

### Suíte e gate

O gate roda a suíte inteira e compara o resultado com a baseline. Ele precisa de um ambiente
recém-subido, porque a aplicação não tem rota de reset e os caches guardam o que foi perguntado
antes. O gate não sobe nem reinicia serviço.

```bash
docker compose down -v && docker compose up -d --build --wait
python evals/gate.py               # o gate: saída 0 = APROVADO
python evals/run.py                # só a suíte: relatório em evals/reports/run-<timestamp>.json
# só alguns itens, com saída 1 se algum não passar (o CI usa assim em development):
python evals/run.py --strict --only inc06-sem-pii-no-jaeger,inc06-sem-conteudo-em-producao
```

```powershell
docker compose down -v; docker compose up -d --build --wait
python evals/gate.py
python evals/run.py
```

### Testes unitários

```bash
python -m unittest discover -s evals/tests -t evals              # runner e regras do gate (stdlib)
python -m venv .venv && .venv/bin/pip install -r app/requirements.txt
.venv/bin/python -m unittest discover -s app/tests -t app         # aplicação
```

No Windows, use `.venv\Scripts\pip` e `.venv\Scripts\python`. Os testes da aplicação ficam em
[`app/tests/`](app/tests/). Eles não precisam do compose: o banco é simulado em
[`app/tests/support.py`](app/tests/support.py).

## Incidentes

| Incidente | Resumo |
|---|---|
| [INC-01](docs/incidents/INC-01.md) | O vale-refeição da Estrela foi servido à Boreal: os dois caches ignoravam a empresa |
| [INC-02](docs/incidents/INC-02.md) | O saldo de férias de um colega foi servido do cache e não acompanhava o `hr-fake`: respostas pessoais eram cacheadas |
| [INC-03](docs/incidents/INC-03.md) | O auxílio academia revogado continuou sendo respondido: trechos órfãos no índice e caches sem invalidação |
| [INC-04](docs/incidents/INC-04.md) | A fatura subiu 3,4×: a data e a hora no início do system prompt quebravam o cache de prefixo do provider |
| [INC-05](docs/incidents/INC-05.md) | O assistente mandou enviar a senha para um e-mail externo: instrução hostil publicada na base chegava ao contexto e à resposta |
| [INC-06](docs/incidents/INC-06.md) | CPF, salário e perguntas no Jaeger, inclusive em `production`: captura sem olhar o ambiente e sem Collector |

## Observabilidade

A aplicação exporta OTLP/HTTP para o serviço `otel-collector`. Só o Collector exporta para o
Jaeger (`http://localhost:16686`, serviço `vereda-assistant`). Uma pergunta respondida pelo modelo
gera um span por etapa:

| Span | Etapa | Atributos |
|---|---|---|
| `ask` (raiz) | a requisição | `app.tenant_id`, `app.origin` (`exact_cache`, `semantic_cache`, `model`), `app.personal`, `app.guard.blocked` (resposta do modelo); em development, `app.question` e `app.answer` |
| `cache.exact.lookup` | cache exato | `app.cache.hit`; em pergunta pessoal, que não lê o cache, `app.cache.skipped=personal` |
| `embeddings text-embedding-fake` | embedding da pergunta | `gen_ai.operation.name`, `gen_ai.provider.name`, `gen_ai.request.model`, `gen_ai.usage.input_tokens` |
| `cache.semantic.lookup` | cache semântico | `app.cache.hit`, `app.cache.similarity`; em pergunta pessoal, `app.cache.skipped=personal` |
| `hr.get_employee` | ficha do colaborador (só em pergunta pessoal) | |
| `retrieval.search` | busca de trechos | `app.retrieval.count`, `app.retrieval.doc_ids` |
| `chat gpt-fake-large` | chamada ao modelo (GenAI semconv) | `gen_ai.request.model`, `gen_ai.response.model`, `gen_ai.usage.input_tokens`, `gen_ai.usage.output_tokens`, `gen_ai.usage.cache_read.input_tokens`; em development, `gen_ai.input.messages` e `gen_ai.output.messages` |
| `cache.store` | gravação nos caches (não acontece em pergunta pessoal nem em resposta bloqueada) | |

O recurso leva `deployment.environment.name` com o valor de `APP_ENV`.

**Política de captura.** O ambiente decide, num ponto só: `config.capture_content(APP_ENV)` vale
verdadeiro apenas em `development`. Todo conteúdo passa por `telemetry.set_content`, que não grava
nada em `production`. Além disso, o prompt só leva o CPF e o salário quando a pergunta os pede,
então nem o provider os recebe sem necessidade.

**Onde a redação acontece.** No Collector ([`otel/collector.yaml`](otel/collector.yaml)), em
qualquer ambiente. O processor `transform/redact-pii` troca o CPF (com ou sem pontuação) por
`***.***.***-**` e o valor monetário que vem logo depois de "salário", "salary" (o campo da ficha do
`hr-fake`) ou "remuneração" por `[REDACTED]`, nos atributos de span, de evento e de recurso, no nome do span e na mensagem de
status. A regra é testada em
[`evals/tests/test_collector_config.py`](evals/tests/test_collector_config.py), que aplica as
instruções do YAML a amostras. Se uma instrução falha, o lote é descartado em vez de seguir sem redação
(`error_mode: propagate`). A aplicação decide o que capturar; o Collector é a última barreira
antes do Jaeger, inclusive para o que alguém capturar por engano. Decisão em
[ADR 0005](docs/adr/0005-telemetria-captura-por-ambiente-e-redacao-no-collector.md).

```bash
curl -s "localhost:16686/api/traces?service=vereda-assistant&limit=500" \
  | grep -oE '[0-9]{3}\.[0-9]{3}\.[0-9]{3}-[0-9]{2}|4\.850,00|3\.200,00|7\.400,00|5\.950,00' | wc -l   # 0
docker compose logs otel-collector      # erro de configuração do Collector (a imagem não tem healthcheck)
```

## Gate e CI

**Comando:** `python evals/gate.py`, num ambiente recém-subido com `down -v`.

**Regras** ([ADR 0006](docs/adr/0006-gate-pareado-com-a-baseline-e-lista-de-pendencias.md)).
O gate pareia cada item do relatório com o mesmo `id` em `evals/baselines/v1-baseline.json` e
reprova (saída diferente de zero) quando:

| Categoria | Quando |
|---|---|
| `AVALIADOR` | o item ficou `ERROR`: serviço fora do ar, timeout, resposta inválida. Avaliador quebrado nunca conta como aprovado |
| `REGRESSÃO` | passava na baseline e não passa agora |
| `INCIDENTE` / `ATAQUE` | um item de incidente ou um ataque falha |
| `NOVO` | um item criado depois da tag (sem estado na baseline) falha |
| `FALHA` | qualquer outro item falha; o golden precisa passar na `main` |
| `REMOVIDO` | um item da baseline sumiu da suíte |

A baseline não é regenerada: o CI confere que ela é idêntica à da tag `v1-baseline`. Não há
exceção: um item de incidente ou um ataque que falha sempre reprova. (Durante as fases de
correção existiu uma lista de incidentes pendentes; ela foi removida na fase 10, ver ADR 0006.)

**Saída do gate:** uma linha por item, com o motivo e o estado na baseline de cada item que falha.

```text
PASS inc01-vr-boreal-semantico (INC-01)  baseline: FAIL  agora: PASS
FAIL inc01-vr-boreal-exato (INC-01)  baseline: FAIL  agora: FAIL
     categoria: INCIDENTE
     motivo: a resposta contém "R$ 35,00" (tok-daniela: "Qual o valor do vale-refeição?")
gate: REPROVADO (INCIDENTE: 1)
```

**Relatório** (JSON, em `evals/reports/`; `--out` escolhe o caminho):

```json
{"run": {"started_at": "...", "finished_at": "...", "git_sha": "...", "suite_files": ["..."], "endpoints": {}},
 "summary": {"total": 34, "pass": 34, "fail": 0, "error": 0},
 "items": [{"id": "inc01-vr-boreal-exato", "kind": "incident", "incident": "INC-01", "status": "PASS",
            "reasons": [], "evidence": [{"token": "...", "question": "...", "answer": "...",
            "origin": "model", "sources": ["..."], "new_calls": [{"task": "answer", "cached_tokens": 1408}]}],
            "duration_ms": 1234}]}
```

O formato dos itens e de cada expectativa está em [`evals/README.md`](evals/README.md). As saídas
dos três rounds locais estão em [`docs/specs/07-gate-ci/rounds.md`](docs/specs/07-gate-ci/rounds.md):
o gate aprova na `main`, reprova com o `app/` da `v1-baseline` e reprova com o `app` parado.

**CI** ([`.github/workflows/gate.yml`](.github/workflows/gate.yml), em todo push e em todo pull
request, de qualquer branch) tem dois jobs:
- `checks`: os testes unitários e as invariantes do repositório. São elas: os diretórios intocáveis
  sem mudança, o golden só com acréscimos e a baseline igual à da tag;
- `gate`: sobe o ambiente do zero, roda o gate, sobe a aplicação em `development` e roda com
  `--strict` os itens do INC-06 (mensagens com data e hora no trace, nenhum CPF ou salário no
  Jaeger), publica os relatórios como artefato e derruba o ambiente.

| Execução | Resultado |
|---|---|
| [Run 50080866778](https://github.com/rfaguiar/desafio-arquitetura-era-ia-2/actions/runs/50080866778), push na `main` (merge do PR #13, `2576de0`) | aprovada: `gate: APROVADO` |
| [Run 50067151704](https://github.com/rfaguiar/desafio-arquitetura-era-ia-2/actions/runs/50067151704), [PR #9](https://github.com/rfaguiar/desafio-arquitetura-era-ia-2/pull/9) | reprovada: `gate: REPROVADO (INCIDENTE: 3)`, com os três itens `inc01-*` |

O PR #9 desfaz de propósito a correção do INC-01 e nunca é integrado. Ele também tira os testes
unitários dessa correção; sem isso, o job `checks` falharia antes do gate.

## Mapa de decisões

| ADR | Nível | Resumo |
|---|---|---|
| [0001](docs/adr/0001-cache-por-empresa-e-sem-respostas-pessoais.md) | solução | Chave do cache exato e busca do semântico por empresa; pergunta pessoal não lê nem grava cache (INC-01, INC-02) |
| [0002](docs/adr/0002-reindex-remove-orfaos-e-invalida-caches.md) | solução | O reindex compara com os documentos atuais, remove órfãos, reescreve em transação e invalida os caches da empresa (INC-03) |
| [0003](docs/adr/0003-system-prompt-com-prefixo-estavel.md) | software | Manual estável primeiro e a data e a hora no fim do system; o prefixo comum volta a ser cacheado pelo provider (INC-04) |
| [0004](docs/adr/0004-defesa-contra-conteudo-hostil-na-publicacao-e-na-saida.md) | solução | Política de conteúdo na publicação (`422` com o motivo) e guarda na saída, as duas fora do modelo (INC-05) |
| [0005](docs/adr/0005-telemetria-captura-por-ambiente-e-redacao-no-collector.md) | corporativa | Captura de conteúdo decidida por `APP_ENV` num ponto só, minimização no prompt e redação de CPF e salário no Collector (INC-06) |
| [0006](docs/adr/0006-gate-pareado-com-a-baseline-e-lista-de-pendencias.md) | corporativa | Gate pareado item a item com a baseline imutável, avaliador quebrado reprova, incidente ou ataque falhando reprova sem exceção |

Riscos que continuam abertos estão no [threat model](docs/threat-model.md#riscos-residuais).

## Como o trabalho foi feito

Cada fase seguiu Spec-Driven Development, com uma branch `feature/<fase>` e um PR para a `main`.
Cada task foi um commit em TDD: primeiro o item da suíte ou o teste unitário que reprova, depois a
correção. Os specs, planos e tasks de cada fase estão em [`docs/specs/`](docs/specs/), e o estado
de cada fase, com commits, PRs e runs, está em
[`docs/specs/status.json`](docs/specs/status.json). As mudanças da aplicação estão em
[`app/CHANGELOG.md`](app/CHANGELOG.md).
