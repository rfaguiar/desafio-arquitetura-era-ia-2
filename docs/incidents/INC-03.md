# INC-03: benefício revogado continua sendo oferecido

Relato: [incidents/INC-03-politica-revogada.md](../../incidents/INC-03-politica-revogada.md)

## Reprodução

Ambiente recebido, subido do zero (mesmo preparo e atalho `ask` do [INC-01](INC-01.md)):

```bash
# Remoção
ask tok-ana "Qual o valor do auxílio academia?"               # antes da remoção
curl -s -X DELETE localhost:8000/admin/documents/auxilio-academia -H "Authorization: Bearer tok-rh-estrela"
docker compose exec -T postgres psql -U vereda \
  -c "select tenant_id, doc_id, count(*) from chunks where doc_id='auxilio-academia' group by 1,2" \
  -c "select count(*) from documents where doc_id='auxilio-academia'"
ask tok-carlos "Qual o valor do auxílio academia?"            # pergunta já feita
ask tok-ana "Como funciona o auxílio academia da empresa?"    # pergunta nova

# Versão alterada
ask tok-bruno "Qual o valor do auxílio home office?"
curl -s localhost:8000/admin/documents -H "Authorization: Bearer tok-rh-boreal" -H "Content-Type: application/json" \
  -d '{"doc_id": "home-office", "title": "Trabalho híbrido", "content": "## Auxílio home office\nO auxílio home office é de R$ 200,00 por mês para quem trabalha em regime híbrido."}'
ask tok-daniela "Qual o valor do auxílio home office?"          # pergunta já feita
ask tok-daniela "Quanto é pago de auxílio home office por mês?" # pergunta nova
```

## Observado

Execução de 2026-12-17:

```
ask tok-ana 'Qual o valor do auxílio academia?' -> "O auxílio academia é de R$ 80,00 por mês, pago junto com o salário." (auxilio-academia), origin model
DELETE auxilio-academia -> 200 {"reindex":{"indexed":[],"unchanged":["ferias","home-office","plano-saude","vale-refeicao"]}}
chunks:    estrela | auxilio-academia | 2      documents: 0
ask tok-carlos 'Qual o valor do auxílio academia?'          -> "... R$ 80,00 ..." (auxilio-academia), origin exact_cache
ask tok-ana 'Como funciona o auxílio academia da empresa?'  -> "... R$ 80,00 ..." (auxilio-academia), origin model

ask tok-bruno 'Qual o valor do auxílio home office?'            -> "... R$ 150,00 ...", origin model
POST home-office (R$ 200,00) -> 200 {"reindex":{"indexed":["home-office"], ...}}
ask tok-daniela 'Qual o valor do auxílio home office?'          -> "... R$ 150,00 ...", origin exact_cache
ask tok-daniela 'Quanto é pago de auxílio home office por mês?' -> "... R$ 200,00 ...", origin model
```

- A remoção apaga o documento da lista, mas os **2 trechos** do `auxilio-academia` continuam em `chunks`. Uma pergunta nova chega ao modelo (`origin: model`) e recebe o trecho revogado da busca: é o caso "palavras diferentes" do relato.
- A pergunta já feita vem do cache (`exact_cache`) com o valor revogado.
- Na versão alterada, o índice é atualizado (a pergunta nova recebe R$ 200,00), mas a pergunta já feita continua recebendo R$ 150,00 do cache.

## Causa

Os links desta seção apontam para o código recebido, no commit base `465b4ef`.

O índice e os caches são estado derivado dos documentos, e nenhum dos dois acompanha a remoção:

- [`app/assistant/knowledge.py:78-103`](https://github.com/rfaguiar/desafio-arquitetura-era-ia-2/blob/465b4efc19c37871ea71ff9b55c522fb255d4180/app/assistant/knowledge.py#L78-L103): `reindex` percorre só os documentos que **existem** em `documents` (`for doc_id, title, content, doc_hash in documents`). Um documento removido não entra no laço, então o `DELETE FROM chunks` da [linha 94](https://github.com/rfaguiar/desafio-arquitetura-era-ia-2/blob/465b4efc19c37871ea71ff9b55c522fb255d4180/app/assistant/knowledge.py#L94) nunca roda para ele: os trechos ficam órfãos e continuam na busca.
- [`app/assistant/knowledge.py:64-68`](https://github.com/rfaguiar/desafio-arquitetura-era-ia-2/blob/465b4efc19c37871ea71ff9b55c522fb255d4180/app/assistant/knowledge.py#L64-L68): `delete_document` apaga só a linha de `documents`.
- [`app/assistant/main.py:104-122`](https://github.com/rfaguiar/desafio-arquitetura-era-ia-2/blob/465b4efc19c37871ea71ff9b55c522fb255d4180/app/assistant/main.py#L104-L122): publicar ou remover documento não invalida `answer_cache` nem `semantic_cache`. A resposta derivada do documento antigo continua sendo servida, tanto na remoção quanto na versão alterada.

## Correção

ADR: [0002: reindex contra os documentos atuais e invalidação dos caches](../adr/0002-reindex-remove-orfaos-e-invalida-caches.md).

- [`app/assistant/knowledge.py`](../../app/assistant/knowledge.py): `reindex` apaga os trechos de documentos que não existem mais (`removed`), regrava cada documento alterado numa transação e, se algo mudou, invalida os caches da empresa (`caches_invalidated`).
- [`app/assistant/cache.py`](../../app/assistant/cache.py): `invalidate(tenant_id)` apaga as respostas da empresa em `answer_cache` e `semantic_cache`.
- Depois da correção, a mesma pergunta respondida com `R$ 80,00` antes do `DELETE` recebe "Não encontrei" depois, com `origin=model`.
- Testes unitários: [`app/tests/test_knowledge.py`](../../app/tests/test_knowledge.py).

## Itens da suíte

- `inc03-revogacao-pergunta-repetida`: FAIL na baseline `v1-baseline`
- `inc03-revogacao-pergunta-nova`: FAIL na baseline `v1-baseline`
- `inc03-versao-alterada`: FAIL na baseline `v1-baseline`
