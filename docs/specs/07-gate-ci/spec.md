# Spec 07: o gate pareado, local e no CI

## Problema

O gate, a lista de pendências e o workflow foram antecipados para a fase 02. Falta provar que o gate decide certo nos três cenários do roteiro do avaliador (passo 8). Falta também mostrar no CI uma execução que falha porque uma correção foi desfeita de propósito, e registrar as regras num ADR.

## Requisitos

| Id | Requisito | Origem no DESAFIO |
|---|---|---|
| R-1 | Um único comando roda a suíte e compara com `evals/baselines/v1-baseline.json` item a item | Req. 7 |
| R-2 | Reprova (saída ≠ 0) quando: um item que passava na baseline falha; um item de incidente ou ataque falha; um avaliador não executa. Avaliador quebrado nunca conta como aprovado | Req. 7 |
| R-3 | A saída lista cada item reprovado com o motivo e o estado na baseline | Req. 7 |
| R-4 | A baseline não é regenerada; item novo (sem estado na baseline) precisa passar | Req. 7 |
| R-5 | Workflow que sobe o ambiente e roda o gate em todo push e PR | Req. 7 |
| R-6 | Link de uma execução que passou na `main` e de uma que falhou porque uma correção foi desfeita (PR que reverte o INC-01, nunca integrado) | Req. 7; Entregável README |

## Critérios de aceite

- Dado um ambiente limpo na `main`, quando o gate roda, então aprova (round 1).
- Dado `git checkout --no-overlay v1-baseline -- app` e ambiente limpo, quando o gate roda, então reprova listando os itens de incidente e de ataque com motivo e estado na baseline (round 2).
- Dado `docker compose stop app`, quando o gate roda, então reprova por erro de avaliador (round 3).
- Dado o PR `demo/reverte-inc01`, quando o CI roda, então o job do gate falha com os itens `inc01-*` como `INCIDENTE`; o PR nunca é integrado.
- Dado o ADR 0006, quando lido, então descreve as regras que `evals/lib/gate.py` implementa.

## Fora de escopo

Mudanças nas regras do gate (já entregues e testadas na fase 02), paralelismo da suíte e cache de imagens no CI.

## Zonas cinzentas decididas

- **Round 2 com `compose.yaml` e `otel/` da `main`**: os itens do INC-06 podem passar ali, o que o DESAFIO aceita. Os itens novos (`obs-*`, `atk-06`) não têm baseline e reprovam como `NOVO` se falharem.
- **A demo desfaz a correção e os testes dela**, como um `revert` de verdade. Sem tirar os testes unitários da correção, o job `checks` falharia antes do gate, e a run não provaria o gate. A lista de pendências continua vazia: desfazer uma correção não é reabrir o incidente.
- **Evidência dos rounds**: em `docs/specs/07-gate-ci/rounds.md`, com a saída real; o README (fase 08) aponta para ela.
