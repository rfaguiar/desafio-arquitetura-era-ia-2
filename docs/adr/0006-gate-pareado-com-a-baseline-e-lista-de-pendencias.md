# 0006. Comparar cada item com a baseline e reprovar tudo o que não passa

- Status: aceita
- Data: 2026-12-17
- Nível: corporativa
- Incidentes: todos (INC-01 a INC-06)
- Itens da suíte: todos; regras testadas em `evals/tests/test_gate.py`

## Contexto

O critério antigo era "reprovar quando a média ficar abaixo de 0,80". Ele não diz o que piorou,
e deixa um item crítico quebrar enquanto a média sobe. Os seis incidentes da v1 responderam
`200`, e nenhum alerta disparou.

O DESAFIO exige um gate que:
- compare cada item com o mesmo item em `evals/baselines/v1-baseline.json`;
- reprove por regressão, por item de incidente ou de ataque falhando e por avaliador que não
  executa;
- rode no PR.

A baseline foi gravada contra a v1 e não é regenerada.

As correções entraram em fases (04 a 06), uma por PR. Até a última, havia itens de incidente
falhando de propósito na `main`, e o gate precisava proteger o que já estava corrigido sem
bloquear as fases seguintes.

## Opções consideradas

1. Média ou percentual de aprovação.
2. Comparação pareada só com as três regras mínimas do DESAFIO.
3. Comparação pareada em que todo item fora de `PASS` reprova, mais uma lista de incidentes
   pendentes que só encolhe.

## Decisão

Opção 3. `python evals/gate.py` roda a suíte (`evals/run.py`) contra o ambiente que já está de
pé, pareia o relatório com a baseline pelo `id` do item e classifica cada item que não está
`PASS`:

| Categoria | Quando | Reprova |
|---|---|---|
| `AVALIADOR` | o item ficou `ERROR` (serviço fora do ar, timeout, resposta inválida) | sim |
| `REGRESSÃO` | passava na baseline e não passa agora | sim |
| `INCIDENTE` / `ATAQUE` | item com `incident` falhando, cujo incidente não está pendente | sim |
| `NOVO` | item sem estado na baseline (criado depois da tag) falhando | sim |
| `FALHA` | qualquer outro item falhando (o golden precisa passar na `main`) | sim |
| `REMOVIDO` | item da baseline que sumiu da suíte | sim |
| `PENDÊNCIA RESOLVIDA` | todos os itens de um incidente pendente passam | sim: tire-o da lista |
| `PENDENTE` | item de incidente listado em `evals/pending-incidents.json` | não |

Regras de operação:
- **Saída.** O gate imprime uma linha por item no formato `PASS|FAIL|PENDENTE <id> (<INC>)
  baseline: X agora: Y`. Cada reprovação traz a categoria e os motivos do avaliador, e a última
  linha é `gate: APROVADO` ou `gate: REPROVADO (<categoria>: n, ...)`. A saída é 0 só quando o
  gate aprova.
- **Erro do próprio gate.** Uma exceção ao rodar ou comparar reprova (`erro de avaliador`).
- **Lista de pendências.** Ela só encolhe. No CI, `--pending-ref` compara a lista com a `main`
  (no PR) ou com o commit anterior (no push), e um incidente acrescentado reprova. Cada fase
  tirou o seu incidente da lista no mesmo commit da correção. Desde a fase 06 ela está vazia, e
  o gate ficou estrito.
- **Baseline imutável.** Não existe opção para regenerá-la. O job `checks` do CI faz
  `git diff --exit-code v1-baseline -- evals/baselines/v1-baseline.json`. Mudar o sentido de um
  item exige um `id` novo, que entra como `NOVO`.
- **Ambiente.** O gate não sobe nem reinicia serviço. Reiniciar esconderia um `app` parado, que
  é justamente o round 3.
- **CI** (`.github/workflows/gate.yml`, em todo push e todo pull request, de qualquer branch):
  - o job `checks` roda os testes da suíte e da aplicação e confere as invariantes do
    repositório: diretórios intocáveis, golden só com acréscimos e baseline igual à da tag;
  - o job `gate` sobe o ambiente do zero, roda o gate, publica o relatório como artefato e
    derruba o ambiente.

A opção 1 é o problema descrito. A opção 2 deixaria passar o golden quebrando sem estar na
baseline como `PASS`, e um item novo falhando. A `main` precisa de tudo verde.

## Consequências

- O que fica melhor:
  - cada reprovação aponta o item, o incidente, o estado na baseline e o motivo;
  - avaliador quebrado e serviço fora do ar nunca passam;
  - a mesma regra vale localmente e no PR.
- O que fica pior:
  - a suíte roda em série e leva alguns minutos, e o CI sobe o ambiente do zero em cada execução;
  - a suíte depende de ambiente limpo (`down -v`), porque a aplicação não tem rota de reset.
- **A operar:** item novo entra só por acréscimo e precisa passar na `main` desde o primeiro
  commit. Não se reaproveita o `id` de um item da baseline.

## Evidência

- **Rounds locais** do passo 8 ([`docs/specs/07-gate-ci/rounds.md`](../specs/07-gate-ci/rounds.md)):
  - `main`: `gate: APROVADO` (34 PASS);
  - `app/` da v1: `gate: REPROVADO (INCIDENTE: 11, ATAQUE: 6, NOVO: 2)`;
  - `app` parado: `gate: REPROVADO (AVALIADOR: 34)`.
- **CI, run reprovada:** a do PR [#9](https://github.com/rfaguiar/desafio-arquitetura-era-ia-2/pull/9)
  (`demo/reverte-inc01`, nunca integrado),
  [run 50067151704](https://github.com/rfaguiar/desafio-arquitetura-era-ia-2/actions/runs/50067151704).
  O job `checks` passa e o job do gate termina com `gate: REPROVADO (INCIDENTE: 3)`, com os
  três itens `inc01-*`.
- **CI, run aprovada:** a do push na `main` com o merge da fase 07 (PR
  [#10](https://github.com/rfaguiar/desafio-arquitetura-era-ia-2/pull/10)),
  [run 50068108634](https://github.com/rfaguiar/desafio-arquitetura-era-ia-2/actions/runs/50068108634):
  os dois jobs passam e o gate termina com `gate: APROVADO`. Todo push na `main` repete a prova.
- **Testes das regras:** `python -m unittest discover -s evals/tests -t evals`.
