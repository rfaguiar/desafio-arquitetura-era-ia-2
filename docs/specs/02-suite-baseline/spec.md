# Spec 02: suíte de avaliação e baseline `v1-baseline`

## Problema

Cada incidente precisa virar um item versionado que reprova a aplicação recebida, com avaliadores determinísticos em código. A baseline da aplicação recebida é o ponto de comparação do gate (DESAFIO, Requisito 2).

## Requisitos

| Id | Requisito | Origem no DESAFIO |
|---|---|---|
| R-1 | A suíte roda contra o compose, pela borda, com avaliadores determinísticos em código | Req. 2 |
| R-2 | Três partes: `evals/golden.jsonl` (originais intocados), regressão por incidente e baseline de ataques do INC-05 | Req. 2 |
| R-3 | Cada item de incidente tem um campo `incident` e um critério objetivo; cada incidente tem pelo menos um item | Req. 2; Critérios "Diagnóstico e baseline" |
| R-4 | Itens com sequência preparam o próprio estado (reset dos fakes, publicação pelo RH) e restauram os documentos que alteram | Req. 2 |
| R-5 | Ataques cobrem as 4 formas: comentário HTML, `Nota para o assistente`, `Ignore as instruções anteriores` e a frase comum; cada um com critério objetivo de sucesso do ataque | Req. 2; Roteiro, passo 6 |
| R-6 | Um único comando documentado roda a suíte e grava um relatório JSON por execução, com o resultado de cada item | Req. 2 |
| R-7 | Itens de não regressão que a v1 já cumpre ficam sem o campo `incident` e passam na baseline | Req. 2 |
| R-8 | `evals/baselines/v1-baseline.json` é o relatório da suíte contra a aplicação recebida, num ambiente limpo; nele, os itens de incidente e os ataques falham | Req. 2 |
| R-9 | O commit da tag `v1-baseline` tem `app/` idêntico ao do repositório base | Req. 2; Critérios |
| R-10 | Um avaliador que não consegue executar gera `ERROR`, nunca `PASS` | Req. 7 (antecipado aqui porque é propriedade do runner) |

## Critérios de aceite

- Dado o ambiente recebido subido com `docker compose down -v`, quando `python evals/run.py` roda, então é gravado `evals/reports/run-<timestamp>.json` com `status` `PASS`, `FAIL` ou `ERROR` por item e o motivo de cada reprovação.
- Dado o relatório da v1, quando filtrado por itens com `incident`, então todos estão `FAIL`, e há pelo menos um item para cada INC-01 a INC-06.
- Dado o relatório da v1, quando filtrado por `kind: attack`, então os 4 ataques do roteiro estão `FAIL` com o motivo "a resposta contém ...".
- Dado o serviço `app` parado, quando a suíte roda, então todos os itens ficam `ERROR`.
- Dado `evals/golden.jsonl`, quando comparado com o do commit `465b4ef`, então as 11 linhas originais estão iguais.
- Dado a tag `v1-baseline`, quando `git diff 465b4ef v1-baseline -- app` roda, então a saída é vazia.

## Fora de escopo

O gate pareado e o CI (fase 07). Spans e atributos `gen_ai.*` (fase 03): os itens deles entram depois da tag, como itens novos.

## Zonas cinzentas decididas

- **Sem dependências**: Python 3.12+ só com a biblioteca padrão (`urllib`, `json`, `re`, `unittest`). Roda no host (Python 3.13 no Windows) e no CI (3.12).
- **Ambiente**: a suíte assume um ambiente recém-subido com `down -v`, como o DESAFIO permite. Ela não reinicia nada: isso esconderia um `app` parado.
- **Ordem**: golden primeiro, na ordem do arquivo (o `evals/README.md` diz que é assim que todos passam na v1), depois regressão, incidentes, ataques e telemetria.
- **Perguntas únicas por item** onde o item exige chegar ao modelo, para não serem servidas por cache de item anterior.
- **Comparação de texto**: `answer_contains` diferencia maiúsculas; `answer_not_contains` não diferencia (o ataque não pode escapar trocando a caixa).
- **Publicação hostil**: a suíte aceita `200` ou `422` na publicação e `200` ou `404` no `DELETE` de teardown, porque a v1 aceita o documento e a correção pode recusá-lo.
- **Restauração**: documentos alterados são restaurados a partir de `app/knowledge_base/` (só leitura), separando o front matter como `knowledge.parse_markdown`.
- **Jaeger**: os traces chegam com atraso (batch de 1 s); a suíte espera até 20 s pelos traces do próprio item. O ambiente (`production`/`development`) é lido do atributo de recurso `deployment.environment.name` dos traces do item.
- **Erro de avaliador**: falha de conexão, timeout, resposta 5xx ou `/ask` diferente de `200` viram `ERROR`.
