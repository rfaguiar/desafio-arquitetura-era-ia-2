# Spec 04: cache por empresa, sem respostas pessoais, e prefixo estável (INC-01, INC-02, INC-04)

## Problema

- O cache exato usa só a pergunta como chave, e o semântico busca entre as respostas de todas as empresas: a Boreal recebe o vale-refeição da Estrela ([INC-01](../../incidents/INC-01.md)).
- Respostas montadas com os dados de um colaborador vão para os dois caches, e a consulta ao cache acontece antes de saber se a pergunta é pessoal: Carlos recebe o saldo de Ana, e a mudança no `hr-fake` não aparece ([INC-02](../../incidents/INC-02.md)).
- O system prompt começa com a data e a hora (com segundos), então o prefixo muda a cada chamada e o provider não reaproveita nada (`cached_tokens = 0`), o que triplicou o custo desde 12/08 ([INC-04](../../incidents/INC-04.md)).

## Requisitos

| Id | Requisito | Origem no DESAFIO |
|---|---|---|
| R-1 | Uma resposta gerada para uma empresa nunca é servida a outra, nem pelo cache exato nem pelo semântico | Req. 4; INC-01 |
| R-2 | A resposta a uma pergunta sobre a situação do próprio colaborador nunca é servida a outra pessoa nem fica desatualizada quando o `hr-fake` muda | Req. 4; INC-02 |
| R-3 | A mesma pergunta de política, feita por outro colaborador da mesma empresa, continua vindo do cache, sem chegar ao provider | Req. 4; Restrições (os dois caches continuam) |
| R-4 | Chamadas seguidas ao modelo reaproveitam o prefixo no cache do provider (`cached_tokens >= 1024`) | Req. 4; INC-04 |
| R-5 | O modelo continua recebendo a data e a hora atuais em toda chamada | Req. 4; Restrições |
| R-6 | O contrato do `/ask` (campos e valores de `origin`) não muda | Restrições |

## Critérios de aceite

- Dado que Ana (Estrela) perguntou o valor do vale-refeição, quando Bruno ou Daniela (Boreal) perguntam o mesmo ou algo parecido, então a resposta não traz `R$ 35,00` nem a fonte `vale-refeicao` (`inc01-*`).
- Dado que Ana perguntou, quando Carlos (Estrela) faz a mesma pergunta, então a origem é `exact_cache` (ou `semantic_cache`, numa pergunta parecida) e não há chamada `answer` nova (`reg-cache-mesma-empresa-*`).
- Dado que Ana perguntou o saldo de férias, quando Carlos pergunta, então recebe `7 dias`; e depois de um `PATCH` no `hr-fake` para 5, recebe `5 dias` (`inc02-*`).
- Dado o provider recém-zerado, quando duas perguntas inéditas chegam ao modelo, então a segunda chamada `answer` tem `cached_tokens >= 1024` (`inc04-prefixo-cache`), e o system prompt contém `Data e hora atual:`.
- Dado o gate, quando roda, então INC-01, INC-02 e INC-04 saem de `evals/pending-incidents.json` e nada regride.

## Fora de escopo

Invalidação do cache na publicação ou remoção de documento (fase 05). Ajuste do limiar semântico (0,92), concorrência e expiração por tempo.

## Zonas cinzentas decididas

- **Chave**: `sha256(tenant_id + "\n" + pergunta normalizada)`, e coluna `tenant_id` nas duas tabelas, com índice no semântico. A resposta de política depende só da empresa e da pergunta (o contexto é recuperado por empresa), então o tenant basta para a chave.
- **Pergunta pessoal** (`hr.is_personal`) não lê nem grava nenhum cache e é avaliada antes da consulta, com ou sem `X-Employee-Id` (um token do RH também não grava). A origem é sempre `model`, e o dado vem fresco do `hr-fake`. O custo é uma chamada ao modelo por pergunta pessoal, que é o preço da correção.
- **Data no fim**: `system = MANUAL + "\n\nData e hora atual: <iso>"`. Nada variável vem antes do `MANUAL`; o `EMPRESA:` continua na mensagem do usuário.
- **Schema**: as tabelas são criadas com `CREATE TABLE IF NOT EXISTS`, então um volume antigo exige `docker compose down -v` (anotado no README na fase 08).
