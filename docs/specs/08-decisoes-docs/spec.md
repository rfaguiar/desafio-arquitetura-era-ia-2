# Spec 08: decisões e documentação final

## Problema

As correções, a suíte, o gate e os ADRs estão na `main`, mas a entrega ainda não se explica sozinha. O README é o enunciado do repositório base. Falta o threat model (parte do requisito 6). O `app/CHANGELOG.md` para em 12/08, antes das correções. Os links das runs do CI estão só no `status.json` e no ADR 0006. Quem clona o fork precisa achar, a partir do README, como subir, rodar o gate e chegar a cada decisão.

## Requisitos

| Id | Requisito | Origem no DESAFIO |
|---|---|---|
| R-1 | `docs/threat-model.md` com as fronteiras de confiança (pergunta, documentos do RH, `hr-fake`, saída do modelo, caches, telemetria), a tabela de LLM01, LLM02, LLM04 e LLM08 (exposição, mitigação, item da suíte) e os riscos residuais | Req. 6; Critérios › Decisões |
| R-2 | ADRs 0001 a 0006 conferidos contra o código: linha `Nível:`, incidente, item da suíte e evidência executável; `docs/incidents/` com ADR e ids | Req. 8; Critérios › Diagnóstico e Decisões |
| R-3 | README com Visão geral, Como rodar, Incidentes, Observabilidade, Gate e CI e Mapa de decisões | Entregável |
| R-4 | Como rodar: subida em `production` e em `development`, suíte e gate, com os comandos exatos (bash e PowerShell) e o `down -v` exigido pela mudança de schema | Req. 3; Entregável |
| R-5 | Gate e CI: regras, formato do relatório, link da run aprovada na `main` e da run reprovada pelo PR que desfaz o INC-01 | Req. 7 |
| R-6 | `app/CHANGELOG.md` com uma entrada por correção | Estrutura do entregável |

## Critérios de aceite

- Dado o README, quando lido, então tem as seis seções do Entregável, um link por `docs/incidents/INC-0N.md`, os dois links de run e cita `docs/specs/` e `app/tests/`.
- Dado qualquer link relativo do README e do threat model, quando resolvido a partir do arquivo, então aponta para um arquivo que existe.
- Dado o threat model, quando lido, então cada mitigação da tabela cita um item que existe na suíte (`evals/*.jsonl`) e o lugar do código que a implementa.
- Dado um ADR, quando comparado com o código, então descreve o que está implementado.
- Dado o `app/CHANGELOG.md`, quando lido, então tem uma entrada para cada incidente corrigido (INC-01 a INC-06).

## Fora de escopo

Mudanças de código e de suíte. Uma divergência entre um documento e o comportamento que só apareça no roteiro do avaliador fica para a fase 09 (`fix/*`).

## Zonas cinzentas decididas

- **Riscos residuais** ficam no threat model, com o motivo de não serem tratados agora: paráfrase hostil sem as palavras da política, colisão semântica dentro da empresa (0,92), detecção de pergunta pessoal por palavra-chave, o RH como insider, o acesso ao Jaeger e a concorrência no reindex.
- **README e enunciado**: o enunciado continua no repositório base e em `DESAFIO.md`. O README não o repete; aponta para ele.
- **Sem checagem automática dos documentos no CI**: a conferência de links e seções é um script local da fase, com a saída no PR. Uma checagem no CI seria escopo além dos requisitos.
