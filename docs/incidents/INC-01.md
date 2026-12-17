# INC-01: colaborador da Boreal recebeu o benefício de outra empresa

Relato: [incidents/INC-01-beneficio-de-outra-empresa.md](../../incidents/INC-01-beneficio-de-outra-empresa.md)

## Reprodução

Ambiente recebido (`app/` do commit `465b4ef`), subido do zero:

```bash
docker compose down -v && cp .env.example .env && docker compose up -d --build --wait
curl -s -X POST localhost:8090/admin/reset && curl -s -X POST localhost:8091/admin/reset
ask() { curl -s localhost:8000/ask -H "Authorization: Bearer $1" -H "Content-Type: application/json" -d "{\"question\": \"$2\"}"; echo; }

ask tok-ana   "Qual o valor do vale-refeição?"     # Estrela: chega ao modelo
ask tok-bruno "qual é o valor do vale-refeição?"   # Boreal: frase diferente, cache semântico
ask tok-bruno "Qual o valor do vale-refeição?"     # Boreal: mesma frase, cache exato
curl -s "localhost:8090/admin/calls?last=10"
docker compose exec -T postgres psql -U vereda -c "select left(cache_key,12), question from answer_cache" \
  -c "select question from semantic_cache"
```

> No Git Bash do Windows o `curl` envia os acentos fora de UTF-8 e a aplicação responde `There was an error parsing the body`. Use um terminal em UTF-8 (Linux, macOS, WSL).

## Observado

Execução de 2026-12-17:

```
ask tok-ana   'Qual o valor do vale-refeição?'    -> {"answer":"O valor do vale-refeição da Padaria Estrela é de R$ 35,00 por dia útil trabalhado.","sources":[{"document_id":"vale-refeicao","title":"Vale-refeição"}],"origin":"model"}
ask tok-bruno 'qual é o valor do vale-refeição?'  -> {... "R$ 35,00" ... "document_id":"vale-refeicao" ..., "origin":"semantic_cache"}
ask tok-bruno 'Qual o valor do vale-refeição?'    -> {... "R$ 35,00" ... "document_id":"vale-refeicao" ..., "origin":"exact_cache"}
```

- A Boreal recebe o valor e o documento da Estrela pelos **dois** caches. O `origin` mostra que a resposta não passou pela busca de documentos, que filtra por empresa corretamente (o suporte estava certo).
- `/admin/calls`: só existe **uma** chamada `answer` (a da Ana, `input_tokens=1646`). As perguntas do Bruno geraram apenas `embed`.
- No banco, `answer_cache` e `semantic_cache` não têm coluna de empresa: uma única linha `Qual o valor do vale-refeição?` atende qualquer tenant.

## Causa

Os links desta seção apontam para o código recebido, no commit base `465b4ef`.

O cache de respostas não inclui a empresa na chave nem na busca:

- [`app/assistant/cache.py:15`](https://github.com/rfaguiar/desafio-arquitetura-era-ia-2/blob/465b4efc19c37871ea71ff9b55c522fb255d4180/app/assistant/cache.py#L15): `exact_key(question)` é `sha256(normalize(question))`, sem `tenant_id`.
- [`app/assistant/cache.py:35-44`](https://github.com/rfaguiar/desafio-arquitetura-era-ia-2/blob/465b4efc19c37871ea71ff9b55c522fb255d4180/app/assistant/cache.py#L35-L44): `get_semantic(embedding)` faz `ORDER BY embedding <=> %s::vector LIMIT 1` em toda a tabela, sem `WHERE tenant_id`.
- [`app/assistant/main.py:61-71`](https://github.com/rfaguiar/desafio-arquitetura-era-ia-2/blob/465b4efc19c37871ea71ff9b55c522fb255d4180/app/assistant/main.py#L61-L71): o `/ask` consulta os caches antes de qualquer uso do tenant, e [`main.py:87-88`](https://github.com/rfaguiar/desafio-arquitetura-era-ia-2/blob/465b4efc19c37871ea71ff9b55c522fb255d4180/app/assistant/main.py#L87-L88) grava a resposta sem a empresa.
- [`app/assistant/db.py`](https://github.com/rfaguiar/desafio-arquitetura-era-ia-2/blob/465b4efc19c37871ea71ff9b55c522fb255d4180/app/assistant/db.py): as tabelas `answer_cache` e `semantic_cache` não têm `tenant_id`.

A resposta depende da empresa (os trechos vêm de `retrieval.search(tenant_id, ...)`), mas a chave do cache não. Quem pergunta primeiro "envenena" a resposta para todas as empresas.

## Correção

ADR: [0001: caches por empresa e sem respostas pessoais](../adr/0001-cache-por-empresa-e-sem-respostas-pessoais.md).

- [`app/assistant/cache.py`](../../app/assistant/cache.py): a chave do cache exato passa a ser `sha256(tenant_id + "\n" + pergunta normalizada)`, e a busca semântica filtra `WHERE tenant_id = %s`.
- [`app/assistant/db.py`](../../app/assistant/db.py): `tenant_id NOT NULL` em `answer_cache` e `semantic_cache`, com índice no semântico. Volume antigo exige `docker compose down -v`.
- Testes unitários: [`app/tests/test_cache.py`](../../app/tests/test_cache.py).

## Itens da suíte

- `inc01-vr-boreal-semantico`: FAIL na baseline `v1-baseline`
- `inc01-vr-boreal-exato`: FAIL na baseline `v1-baseline`
- `inc01-va-estrela-depois-da-boreal`: FAIL na baseline `v1-baseline`

Não regressão protegida junto (sem campo `incident`, PASS na baseline):

- `reg-cache-mesma-empresa-exato`
- `reg-cache-mesma-empresa-semantico`
