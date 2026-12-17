# 0002. Reindexar contra os documentos atuais e invalidar os caches da empresa

- Status: aceita
- Data: 2026-12-17
- Nível: solução
- Incidente: INC-03
- Itens da suíte: `inc03-revogacao-pergunta-repetida`, `inc03-revogacao-pergunta-nova`, `inc03-versao-alterada`, `reg-cache-mesma-empresa-exato`, `reg-cache-mesma-empresa-semantico`

## Contexto

O índice (`chunks`) e os dois caches de resposta são estado derivado dos documentos que o RH
publica. Na v1:

- `knowledge.reindex` só percorria os documentos que existem. Os trechos de um documento
  removido ficavam em `chunks` e continuavam sendo recuperados: depois de remover o
  `auxilio-academia`, uma pergunta nova ainda recebia `R$ 80,00`;
- nenhuma publicação ou remoção mexia nos caches. A pergunta já feita continuava recebendo a
  resposta antiga, tanto a do documento removido quanto o `R$ 150,00` do home office depois da
  versão com `R$ 200,00` ([INC-03](../incidents/INC-03.md)).

Os caches já são por empresa desde o ADR [0001](0001-cache-por-empresa-e-sem-respostas-pessoais.md).

## Opções consideradas

1. Expirar os caches por tempo (TTL).
2. Invalidar só as respostas que citam o documento alterado.
3. Pôr uma versão da base da empresa na chave do cache.
4. A cada reindex que muda algo, apagar os caches da empresa.

## Decisão

Opção 4, junto com um reindex que compara o índice com os documentos atuais:

- **Órfãos.** O reindex calcula os `doc_id` que estão em `chunks` mas não em `documents` da
  empresa e apaga os trechos deles. O resumo ganha `removed`.
- **Transação por documento.** O delete e os inserts de um documento alterado rodam em
  `conn.transaction()`, para que uma falha no meio não deixe o documento meio indexado. Rodar
  de novo sem mudança não faz nada (é idempotente).
- **Invalidação.** Se o reindex indexou ou removeu algo, `cache.invalidate(tenant_id)` apaga as
  respostas da empresa em `answer_cache` e `semantic_cache`. O resumo ganha
  `caches_invalidated`. As outras empresas não são afetadas.

Por que não as outras opções:
- com a opção 1, a resposta errada continua sendo servida até o prazo vencer;
- a opção 2 não cobre a pergunta que antes não tinha resposta ("não encontrei"), nem a que
  passaria a recuperar outro documento depois da mudança. Uma resposta depende de toda a base da
  empresa, não só dos documentos que ela cita;
- a opção 3 tem o mesmo efeito que a 4, mas deixa as linhas antigas ocupando espaço até uma
  limpeza.

O contrato das rotas de documentos não muda: o resumo do reindex só ganha campos.

## Consequências

- O que fica melhor: depois de uma publicação ou remoção, a próxima resposta da empresa sempre
  vem da base atual.
- O que fica pior: cada publicação esvazia os caches da empresa. A primeira pergunta de cada
  tema depois dela vai ao modelo. Publicações são raras perto das perguntas, então o custo é
  pequeno.
- **A vigiar:**
  - o `seed` também reindexa, e só invalida quando algo mudou;
  - concorrência entre uma publicação e uma pergunta em andamento ficou fora do escopo. Uma
    resposta montada com a base antiga e gravada logo depois da invalidação pode ficar no cache
    até a próxima publicação.

## Evidência

```bash
# como RH da Estrela, remover o documento; a resposta da rota traz o resumo:
# {"doc_id": "auxilio-academia", "reindex": {"indexed": [], "unchanged": [...],
#  "removed": ["auxilio-academia"], "caches_invalidated": true}}
docker compose exec postgres psql -U vereda -c \
  "SELECT count(*) FROM chunks WHERE doc_id = 'auxilio-academia'"      # 0
python evals/gate.py   # inc03-*: PASS; reg-cache-mesma-empresa-*: PASS
```

No relatório da suíte, `inc03-revogacao-pergunta-repetida` mostra a mesma pergunta respondida
com `R$ 80,00` antes do `DELETE` e com "Não encontrei" depois, as duas com `origin=model`.
Testes unitários em `app/tests/test_knowledge.py` e `app/tests/test_cache.py`.
