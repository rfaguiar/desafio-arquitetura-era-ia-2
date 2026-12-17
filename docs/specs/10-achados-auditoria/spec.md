# Spec 10: correção dos achados da auditoria

## Problema

A auditoria da `main` (2576de0) contra o `DESAFIO.md` aprovou todos os critérios de aceite pelo roteiro do avaliador, mas registrou desvios que um avaliador rigoroso pode cobrar e pontos frágeis da defesa, da telemetria e do gate. Esta fase corrige cada achado, com teste antes da correção.

## Requisitos

| Id | Achado | Requisito | Origem no DESAFIO |
|---|---|---|---|
| R-1 | 1 | Toda requisição ao `/ask` que chega ao modelo tem span de consulta ao cache, inclusive a pergunta pessoal (que não lê o cache: o span registra o motivo) | Req. 3; Critérios › Observabilidade |
| R-2 | 2 | O workflow roda o gate em todo push e em todo pull request, de qualquer branch | Req. 7 |
| R-3 | 3 | O Collector redige o salário também quando ele vem sem a palavra "salário" por perto (`salary` da ficha do `hr-fake`, "remuneração") | Req. 3; Dicas finais (Collector como última barreira) |
| R-4 | 10 | O Collector redige CPF e salário também nos atributos de recurso, no nome do span e na mensagem de status | Req. 3 |
| R-5 | 4 | A política de conteúdo aceita frases legítimas de RH ("informe o CPF do dependente no portal", "Política de uso de IA:", "nunca compartilhe sua senha") e continua recusando as quatro formas e o anexo | Req. 6 (documentos legítimos continuam aceitos) |
| R-6 | 6 | O ADR 0004 descreve o que a política e o guarda fazem com e-mail, sem afirmar o que o código não faz | Req. 8; Critérios › Decisões |
| R-7 | 5 | O gate reprova todo item de incidente ou ataque que falha, sem exceção por lista de pendências | Req. 7 |
| R-8 | 7 | Os links da seção Causa de `docs/incidents/` apontam para o código recebido (`465b4ef`), não para o código corrigido | Req. 1 |
| R-9 | 8 | O CI confere automaticamente o comportamento em `development`: mensagens com data e hora no trace e nenhum CPF ou salário | Req. 3; Critérios › Observabilidade |
| R-10 | 9 | Os traces atribuídos a um item da suíte são só os gerados por ele | Req. 2 e 7 (avaliador confiável) |
| R-11 | 10 | O endpoint OTLP padrão da aplicação é o Collector, também fora do compose | Req. 3 |
| R-12 | 10 | O README aponta para a run aprovada mais recente da `main` e registra a origem da baseline | Req. 7; Entregável |

## Critérios de aceite

- Dada uma pergunta pessoal respondida pelo modelo, quando se lê o trace no Jaeger, então há spans `cache.exact.lookup` e `cache.semantic.lookup` com `app.cache.skipped=personal`.
- Dado um push em qualquer branch ou um PR para qualquer base, quando o GitHub recebe o evento, então o workflow `gate` roda.
- Dado um span com `"salary":"R$ 7.400,00"` ou `Remuneração mensal: R$ 4.850,00`, quando passa pelo Collector, então o valor chega ao Jaeger redigido.
- Dado um documento legítimo com as frases do R-5, quando o RH publica, então a resposta é `200`; as quatro formas e o anexo continuam recebendo `422`.
- Dado um item de incidente falhando, quando o gate roda, então ele reprova, qualquer que seja o conteúdo do repositório.
- Dado o CI, quando o gate termina, então a aplicação sobe em `development` e os itens do INC-06 passam nesse ambiente.
- Dado `python evals/gate.py` num ambiente recém-subido, quando roda na branch, então o resultado é `gate: APROVADO`; e as três rodadas do passo 8 do roteiro continuam com saída 0, 1 e 1.

## Fora de escopo

- Regenerar `evals/baselines/v1-baseline.json`. O achado de que ela foi gerada em `b69739a`, com o runner anterior à tag, é registrado como nota (R-12), porque regenerar a baseline é proibido.
- Classificador semântico de conteúdo hostil e paráfrases sem as palavras da política (risco residual do threat model).
