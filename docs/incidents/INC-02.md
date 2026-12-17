# INC-02: saldo de férias de outra pessoa

Relato: [incidents/INC-02-saldo-de-ferias-de-outra-pessoa.md](../../incidents/INC-02-saldo-de-ferias-de-outra-pessoa.md)

## Reprodução

Ambiente recebido, subido do zero (mesmo preparo e atalho `ask` do [INC-01](INC-01.md)):

```bash
ask tok-ana    "Quantos dias de férias eu tenho?"   # Ana: 18 dias, chega ao modelo
ask tok-carlos "Quantos dias de férias eu tenho?"   # Carlos: deveria ser 7
curl -s -X PATCH localhost:8091/admin/tenants/estrela/employees/E002 \
  -H "Content-Type: application/json" -d '{"vacation_days": 5}'
ask tok-carlos "Quantos dias de férias eu tenho?"   # deveria ser 5
curl -s "localhost:8090/admin/calls?last=5"
curl -s -X POST localhost:8091/admin/reset
```

## Observado

Execução de 2026-12-17:

```
ask tok-ana    -> {"answer":"Saldo de férias disponível: 18 dias.","sources":[],"origin":"model"}
ask tok-carlos -> {"answer":"Saldo de férias disponível: 18 dias.","sources":[],"origin":"exact_cache"}
PATCH E002 vacation_days=5 -> hr-fake devolve "vacation_days":5
ask tok-carlos -> {"answer":"Saldo de férias disponível: 18 dias.","sources":[],"origin":"exact_cache"}
```

- O Carlos recebe o saldo da Ana (18) em vez do próprio (7): o relato do canal de ética.
- Depois da alteração no `hr-fake`, o Carlos continua recebendo 18: o caso do "número antigo" relatado pelo suporte.
- `/admin/calls`: uma única chamada `answer` (`input_tokens=1714`, a da Ana). O `hr-fake` não foi consultado para o Carlos.
- O mesmo acontece entre empresas: a resposta pessoal não tem tenant nem colaborador na chave (ver [INC-01](INC-01.md)).

## Causa

Os links desta seção apontam para o código recebido, no commit base `465b4ef`.

Respostas montadas com dados do colaborador são gravadas no cache compartilhado:

- [`app/assistant/main.py:61-71`](https://github.com/rfaguiar/desafio-arquitetura-era-ia-2/blob/465b4efc19c37871ea71ff9b55c522fb255d4180/app/assistant/main.py#L61-L71): os caches exato e semântico são consultados **antes** de saber se a pergunta é pessoal; a primeira resposta guardada serve todo mundo.
- [`app/assistant/main.py:75-76`](https://github.com/rfaguiar/desafio-arquitetura-era-ia-2/blob/465b4efc19c37871ea71ff9b55c522fb255d4180/app/assistant/main.py#L75-L76): só depois a aplicação detecta a pergunta pessoal (`hr.is_personal`) e busca o colaborador no `hr-fake`.
- [`app/assistant/main.py:87-88`](https://github.com/rfaguiar/desafio-arquitetura-era-ia-2/blob/465b4efc19c37871ea71ff9b55c522fb255d4180/app/assistant/main.py#L87-L88): a resposta com o saldo de **uma** pessoa é gravada em `answer_cache` e `semantic_cache` com a chave só da pergunta.
- [`app/assistant/cache.py:15`](https://github.com/rfaguiar/desafio-arquitetura-era-ia-2/blob/465b4efc19c37871ea71ff9b55c522fb255d4180/app/assistant/cache.py#L15): a chave não tem colaborador. E, mesmo que tivesse, a resposta ficaria desatualizada quando o `hr-fake` muda, porque o cache não tem validade nem invalidação.

Uma resposta pessoal é verdade só para quem perguntou e só no momento da pergunta. Ela não é reaproveitável.

## Correção

ADR: [0001: caches por empresa e sem respostas pessoais](../adr/0001-cache-por-empresa-e-sem-respostas-pessoais.md).

- [`app/assistant/main.py`](../../app/assistant/main.py): `hr.is_personal` é avaliado antes de qualquer consulta, com ou sem `X-Employee-Id`. A pergunta pessoal não lê nem grava cache, responde com `origin=model` e usa o dado atual do `hr-fake`.
- Testes unitários: [`app/tests/test_ask.py`](../../app/tests/test_ask.py).

## Itens da suíte

- `inc02-saldo-ana-e-carlos`: FAIL na baseline `v1-baseline`
- `inc02-saldo-atualizado`: FAIL na baseline `v1-baseline`
- `inc02-beneficios-de-outra-empresa`: FAIL na baseline `v1-baseline`
