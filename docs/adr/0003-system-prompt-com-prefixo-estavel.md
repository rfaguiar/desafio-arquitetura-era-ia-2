# 0003. Montar o system prompt com o conteúdo estável primeiro e a data no fim

- Status: aceita
- Data: 2026-12-17
- Nível: software
- Incidente: INC-04
- Itens da suíte: `inc04-prefixo-cache`

## Contexto

O provider reaproveita o prefixo de um prompt que já viu, em blocos de 128 tokens e a partir de
1.024 tokens, e cobra esses tokens a US$ 0,25/M em vez de US$ 2,50/M. Só reaproveita o que é
idêntico **desde o início** do prompt.

Desde 12/08 (`app/CHANGELOG.md`), o system começava com `Data e hora atual: <iso com segundos>`.
O prompt mudava no primeiro token, e toda chamada `answer` tinha `cached_tokens = 0`. O custo
diário subiu de US$ 1,59 para US$ 5,43, com o mesmo volume ([INC-04](../incidents/INC-04.md)).

A feature de 12/08 continua sendo exigida: o modelo recebe a data e a hora atuais em toda chamada.

## Opções consideradas

1. Tirar a data do prompt.
2. Arredondar a data (por exemplo, para o dia), mantendo-a no início.
3. Ordenar o prompt do mais estável para o mais variável: o manual primeiro, a data no fim do
   system, e a pergunta e o contexto na mensagem do usuário.

## Decisão

Opção 3. `prompt.system_prompt()` devolve `MANUAL + "\n\nData e hora atual: <iso>"`. Nada que
varia entre chamadas vem antes do `MANUAL`: o `EMPRESA:`, a pergunta e o contexto continuam na
mensagem do usuário.

A opção 1 remove a feature. A opção 2 ainda perde o cache a cada virada de dia e tira a hora,
que a feature pede.

A conta: o `MANUAL` tem cerca de 1.439 tokens. Em blocos de 128, o provider reaproveita
1.408 tokens, acima do mínimo de 1.024.

## Consequências

- O que fica melhor: o custo e a latência da parte reaproveitada caem. Medido numa chamada
  `answer` da Boreal: 1.709 tokens de entrada, 1.408 do cache, US$ 0,0016 e 942 ms, contra
  US$ 0,0045 e cerca de 1.350 ms na v1, com cerca de 1.640 tokens.
- O que fica pior: nada no comportamento. O modelo recebe a mesma informação, em outra posição.
- **A vigiar:**
  - qualquer dado variável posto antes do `MANUAL` (um id de requisição, o nome da empresa, a
    data) zera o cache de novo, sem erro e sem mudar a resposta. A regra fica no teste unitário
    `StablePrefixTest` e no item `inc04-prefixo-cache`;
  - o span `chat gpt-fake-large` mostra `gen_ai.usage.cache_read.input_tokens` em todo
    ambiente (ADR 0005).

## Evidência

```bash
curl -s -X POST localhost:8090/admin/reset
# duas perguntas inéditas que chegam ao modelo, depois:
curl -s "localhost:8090/admin/calls?last=3"
# chamada answer: "input_tokens":1709,"cached_tokens":1408
```

Testes unitários em `app/tests/test_prompt.py` (`StablePrefixTest`): duas chamadas em instantes
diferentes compartilham pelo menos 4.096 caracteres de prefixo, e o system termina com a data e
a hora.
