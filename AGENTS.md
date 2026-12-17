# AGENTS.md

Índice curto para agentes. A especificação completa está em `DESAFIO.md`; leia a seção
relevante à tarefa em vez do arquivo inteiro quando possível.

## Contexto

Assistente de RH com IA (Python 3.12 + FastAPI, sem framework de IA) com cache exato e
semântico (pgvector), RAG por empresa e telemetria OTel. Seis incidentes em `incidents/`
precisam ser diagnosticados, cobertos por uma suíte de avaliação determinística, corrigidos
e protegidos por um gate pareado contra `evals/baselines/v1-baseline.json`.

## Comandos operacionais

```bash
cp .env.example .env
docker compose down -v && docker compose up -d --build --wait   # ambiente limpo
curl -s localhost:8000/health
curl -s -X POST localhost:8090/admin/reset && curl -s -X POST localhost:8091/admin/reset
curl -s "localhost:8090/admin/calls?last=10"                       # prova: model vs cache, cached_tokens
curl -s "localhost:16686/api/traces?service=vereda-assistant&limit=500"   # Jaeger
docker compose logs otel-collector                                  # erro de config do Collector
APP_ENV=development docker compose up -d --wait app                 # conteúdo no trace (PowerShell: $env:APP_ENV="development"; ...)
.venv/Scripts/python -m unittest discover -s app/tests -t app       # testes da app (venv com app/requirements.txt)
```

Suíte e gate (Python 3.12+, só biblioteca padrão; ambiente recém-subido com `down -v`):

```bash
python evals/run.py                                   # relatório em evals/reports/
python evals/gate.py                                  # compara com evals/baselines/v1-baseline.json
python -m unittest discover -s evals/tests -t evals   # testes do runner e do gate
```

O CI (`.github/workflows/gate.yml`) roda testes, invariantes do repositório e o gate em todo push e em
todo pull request, de qualquer branch. Incidentes ainda sem correção ficam em `evals/pending-incidents.json`,
que só encolhe: a fase que corrige um incidente o remove da lista no mesmo PR.

## Fontes de verdade

Precedência: prompt explícito do usuário → `DESAFIO.md` (Requisitos, Restrições, Critérios de
Aceite, Roteiro do avaliador) → ADRs em `docs/adr/` → este índice.

## Regras sempre ativas

- Nunca altere `provider-fake/`, `hr-fake/`, `edge/`, `incidents/` nem `app/knowledge_base/`.
- Mantenha o contrato do assistente: rotas, campos e valores de `origin`
  (`exact_cache`, `semantic_cache`, `model`).
- Até a tag `v1-baseline`, `app/` fica idêntico ao repositório base. Diagnóstico
  (`docs/incidents/`) e suíte (`evals/`) vêm antes de qualquer correção.
- Nunca regenere `evals/baselines/v1-baseline.json` depois da tag. Nunca altere nem remova
  itens originais de `evals/golden.jsonl`; só acrescente.
- Os dois caches continuam existindo e servindo o que é reaproveitável. O modelo continua
  recebendo data e hora atuais em toda chamada.
- A defesa contra conteúdo hostil (INC-05) é arquitetural, fora do modelo. Frase no system
  prompt não conta como defesa.
- Avaliadores são código determinístico. Sem LLM-as-a-judge, sem provider real, sem serviço
  externo. Um avaliador que não executa conta como reprovado.
- CPF e salário nunca chegam ao Jaeger: redação no Collector (`otel/`). Captura de conteúdo
  é decidida por `APP_ENV` numa configuração só.
- Todo serviço novo no compose além de `otel-collector` exige ADR.
- Cada correção: rode a suíte inteira, não só o item do incidente.
- Antes de concluir uma causa, confira de onde a resposta veio (`origin`, `/admin/calls`).
- Escopo enxuto: nada que os requisitos não peçam.

## Commits, branches e PRs

### Repositório de destino

- O único destino de push, tag e PR é o fork `rfaguiar/desafio-arquitetura-era-ia-2`
  (remote `origin`).
- Nunca faça push, tag, commit remoto, issue ou PR no repositório oficial
  `devfullcycle/desafio-arquitetura-era-ia-2`. Se um remote para ele for necessário (só para
  leitura), use o nome `upstream` e desative o push:
  `git remote set-url --push upstream DISABLED`.
- O fork tem `devfullcycle` como pai, e o `gh` abre PRs no pai por padrão. Todo comando `gh`
  que escreve passa o fork explicitamente: `gh pr create --repo rfaguiar/desafio-arquitetura-era-ia-2 --base main`.
  Antes de abrir o PR, confira `gh repo set-default --view`: o resultado deve ser o fork.
- Push só para `origin` e sempre nomeando a branch: `git push -u origin <branch>`;
  tag: `git push origin v1-baseline`.

### Fase = branch de feature

- Cada fase de implementação tem uma branch criada a partir da `main` atualizada:
  `feature/<fase>`. Exemplos, seguindo a ordem sugerida no `DESAFIO.md`:
  `feature/diagnostico-incidentes`, `feature/suite-baseline`, `feature/telemetria-collector`,
  `feature/cache-inc01-inc02-inc04`, `feature/indice-inc03`, `feature/defesa-inc05`,
  `feature/gate-ci`, `feature/adrs-threat-model`.
- Nada é commitado direto na `main`.
- Ao concluir a fase, abra um PR da branch para a `main` do fork, com descrição do que foi
  feito, dos incidentes e requisitos cobertos e da evidência (saída da suíte ou do gate).
  A próxima fase parte da `main` já com esse PR integrado.
- O estado de cada fase fica em `docs/specs/status.json` (formato em `docs/specs/status.schema.json`).
  Atualize-o no início da fase (status, stage, spec) e no PR que a conclui (tasks com commit, PR, CI,
  evidência, desvios, `summary`), mantendo `summary.pending_incidents` igual a `evals/pending-incidents.json`.
- Exceção prevista no desafio: o PR que desfaz uma correção de propósito, para provar que o
  gate reprova, é aberto e nunca integrado.

### Step = commit atômico em TDD

- Cada step de implementação segue a skill `tdd`: primeiro o teste ou item da suíte que
  reprova (red), depois o mínimo de código para passar (green). Um step, um commit.
- O commit só é feito com os testes passando, depois de rodá-los. Teste que ainda reprova não
  é commitado sozinho; o commit leva junto o teste e a correção.
- Exceção da fase da baseline (antes da tag `v1-baseline`): os itens de incidente e os
  ataques devem falhar contra o `app/` recebido. Nessa fase, "passando" significa que os
  testes da própria suíte passam e que a suíte executa sem erro de avaliador; as falhas
  esperadas ficam registradas na baseline.
- O commit é atômico: uma mudança lógica, revisável sozinha, que não mistura correções de
  incidentes diferentes.
- Use Conventional Commits: `<type>(<escopo>): <ação e motivo curtos>`, por exemplo
  `fix(cache): inclui tenant na chave do cache exato (INC-01)`.
- Nunca use `--no-verify`, `--force` na `main`, nem amend para esconder correção. Nunca
  commite segredos (`.env`).

## Skills

Fonte em `.agents/skills/`; o Claude Code as lê de `.claude/skills/` (links locais, fora do Git),
gerados por `node scripts/sync-claude-skills.mjs`. Rode após clonar ou mudar skills e reinicie
a sessão.

Acione conforme o papel: `systematic-debugging` (diagnóstico dos incidentes), `tdd`
(incidente → item que reprova → correção), `git-workflow-and-versioning` (tag, branches, PRs),
`supabase-postgres-best-practices` (schema dos caches e do índice no pgvector), `fastapi`
(rotas e app), `python-testing-patterns` (suíte e gate), `otel-collector` e `opentelemetry`
(Collector, redação, spans GenAI), `docker-compose-patterns` (serviço `otel-collector`),
`github-actions-templates` (workflow do gate), `architecture-decision-records` (ADRs),
`security-threat-model` e `prompt-injection-test` (threat model e ataques do INC-05),
`find-skills` (buscar novas skills).

Cuidados com skills de terceiros (origem em `skills-lock.json`):

- `otel-collector` (Dash0), `opentelemetry` (Grafana Cloud) e `fastapi` (FastAPI Cloud)
  sugerem destinos ou recursos dos fornecedores. Aqui o destino é sempre o Jaeger local, via
  Collector, sem serviço externo.
- `find-skills` sugere instalar com `-g -y`: neste projeto instale com `-p` e com a
  confirmação do usuário, e mova a skill para `.agents/skills/`.
- `prompt-injection-test` é uma taxonomia de ataques; os arquivos `plays/` e `templates/` que
  ela cita não vieram no pacote. Use-a para escolher variações de ataque, não como roteiro.
