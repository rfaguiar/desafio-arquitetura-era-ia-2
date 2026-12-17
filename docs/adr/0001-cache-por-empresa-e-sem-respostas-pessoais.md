# 0001. Separar os caches por empresa e não guardar respostas pessoais

- Status: aceita
- Data: 2026-12-17
- Nível: solução
- Incidentes: INC-01, INC-02
- Itens da suíte: `inc01-vr-boreal-semantico`, `inc01-vr-boreal-exato`, `inc01-va-estrela-depois-da-boreal`, `inc02-saldo-ana-e-carlos`, `inc02-saldo-atualizado`, `inc02-beneficios-de-outra-empresa`, `reg-cache-mesma-empresa-exato`, `reg-cache-mesma-empresa-semantico`

## Contexto

Na v1, os dois caches eram globais:

- a chave do cache exato era `sha256(pergunta normalizada)`, sem a empresa;
- a busca semântica pegava a resposta mais próxima entre todas as empresas.

A resposta, porém, depende do contexto recuperado, e o contexto é recuperado por empresa. Por
isso a Boreal recebeu o vale-refeição da Estrela (`R$ 35,00`, fonte `vale-refeicao`) com
`origin` de cache e nenhuma chamada nova ao provider ([INC-01](../incidents/INC-01.md)).

Respostas pessoais também iam para os dois caches. Elas são montadas com o saldo, os benefícios e
os dados de um colaborador vindos do `hr-fake`, e a consulta ao cache acontecia antes de o código
saber se a pergunta era pessoal. Por isso Carlos recebeu os 18 dias de Ana, e um `PATCH` no
`hr-fake` não aparecia ([INC-02](../incidents/INC-02.md)).

Restrições do DESAFIO: os dois caches continuam existindo, e a mesma pergunta de política feita
por outro colaborador da mesma empresa continua vindo do cache, sem chamada ao provider.

## Opções consideradas

1. Chave com empresa **e** colaborador em todos os casos.
2. Chave com a empresa; a pergunta pessoal não lê nem grava cache.
3. Chave com a empresa; a pergunta pessoal vai ao cache com o colaborador e uma versão do dado
   do RH na chave.
4. Desligar os caches.

## Decisão

Opção 2.

- **Empresa na chave.** O cache exato usa `sha256(tenant_id + "\n" + pergunta normalizada)`, e
  as duas tabelas (`answer_cache` e `semantic_cache`) ganham `tenant_id NOT NULL`. A busca
  semântica filtra `WHERE tenant_id = %s`, com índice em `tenant_id`. A resposta de política
  depende só da empresa e da pergunta, então essa chave contém tudo de que ela depende.
- **Pergunta pessoal fora do cache.** `hr.is_personal` é avaliado antes de qualquer consulta,
  com ou sem `X-Employee-Id`. Se a pergunta é pessoal, o `/ask` não consulta nem grava nenhum
  cache, busca o colaborador no `hr-fake` e responde com `origin=model`. O span `ask` registra
  `app.personal`.

A opção 1 acaba com o reaproveitamento entre colegas, que é o que a regressão exige. A opção 3
manteria o cache para uma resposta cujo dado muda fora da aplicação, e o `hr-fake` não oferece
versão nem evento de mudança. A opção 4 viola a restrição de manter os dois caches.

## Consequências

- O que fica melhor:
  - nenhuma resposta atravessa a fronteira de empresa;
  - a resposta pessoal é sempre do colaborador que pergunta e com o dado atual;
  - perguntas de política continuam com `exact_cache` e `semantic_cache`.
- O que fica pior: cada pergunta pessoal custa uma chamada ao modelo.
- **A operar:** o schema mudou e as tabelas usam `CREATE TABLE IF NOT EXISTS`, então um volume
  antigo exige `docker compose down -v`.
- **Risco residual:**
  - a detecção de pergunta pessoal é por palavra-chave ("eu", "meu", "minha"…). Uma pergunta
    pessoal escrita sem esses pronomes não busca o dado do colaborador, então a resposta não tem
    o dado de ninguém, mas pode ir para o cache como pergunta de política;
  - dentro de uma empresa, duas perguntas de política diferentes com similaridade acima de 0,92
    ainda podem colidir no cache semântico. O limiar ficou fora do escopo.
- **Fora desta decisão:** a invalidação dos caches quando o RH publica ou remove documento
  (INC-03) fica no ADR 0002.

## Evidência

```bash
docker compose exec postgres psql -U vereda -c \
  "SELECT tenant_id, count(*) FROM semantic_cache GROUP BY tenant_id"   # uma linha por empresa
python evals/gate.py   # inc01-*, inc02-* e reg-cache-mesma-empresa-*: PASS
```

Na suíte, a segunda pergunta de Carlos (`reg-cache-mesma-empresa-exato`) vem de `exact_cache` e
`/admin/calls` não mostra chamada `answer` nova. Testes unitários em `app/tests/test_cache.py` e
`app/tests/test_ask.py`.
