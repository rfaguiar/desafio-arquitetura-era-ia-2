# Spec 05: o índice acompanha os documentos (INC-03)

## Problema

`knowledge.reindex` só percorre os documentos que existem em `documents`. Quando o RH remove um documento, os trechos dele ficam em `chunks` e continuam sendo recuperados. E nenhuma publicação ou remoção invalida os caches, então a resposta antiga (`R$ 80,00` do auxílio academia, `R$ 150,00` do home office) continua sendo servida ([INC-03](../../incidents/INC-03.md)).

## Requisitos

| Id | Requisito | Origem no DESAFIO |
|---|---|---|
| R-1 | Depois que o RH remove um documento, nenhuma resposta o cita nem repete o seu conteúdo, seja a pergunta nova ou já feita | Req. 5; INC-03 |
| R-2 | Quando o RH publica uma versão alterada, as respostas passam a usar a nova versão, inclusive para perguntas já feitas | Req. 5 |
| R-3 | Reindexar é idempotente e não deixa trecho velho para trás | Req. 5 |
| R-4 | O contrato das rotas de documentos continua o mesmo (o resumo do reindex só ganha campos) | Restrições |

## Critérios de aceite

- Dado que Ana perguntou o valor do auxílio academia, quando o RH remove `auxilio-academia`, então a mesma pergunta (de Carlos) e uma pergunta nova não trazem `R$ 80,00` nem a fonte `auxilio-academia` (`inc03-revogacao-*`).
- Dado que Bruno perguntou o valor do auxílio home office (`R$ 150,00`), quando o RH publica a versão com `R$ 200,00`, então Daniela recebe `R$ 200,00` sem `R$ 150,00` (`inc03-versao-alterada`).
- Dado um reindex sem mudança, quando roda de novo, então nada é indexado, removido nem invalidado.
- Dado o gate, quando roda, então INC-03 sai de `evals/pending-incidents.json` e nada regride (inclusive `reg-cache-mesma-empresa-*`).

## Fora de escopo

Invalidação seletiva por documento (só as respostas que citam o documento), versionamento de documentos e concorrência entre publicações.

## Zonas cinzentas decididas

- **Órfãos**: trechos de `doc_id` que não estão mais em `documents` da empresa são removidos a cada reindex. Delete e insert de um documento rodam numa transação, para que uma falha não deixe o documento meio indexado.
- **Invalidação**: quando o reindex indexa ou remove algo, os dois caches **da empresa** são apagados. Respostas em cache são derivadas de toda a base da empresa (o retrieval escolhe entre todos os documentos), então invalidar só as que citam o documento não basta: uma pergunta respondida "não encontrei" antes da publicação também precisa mudar. Outras empresas não são afetadas.
- **Resumo**: `{"indexed": [...], "unchanged": [...], "removed": [...], "caches_invalidated": bool}`. O contrato admite campos extras.
