# INC-04: o custo com IA mais que triplicou, sem nenhum erro

Relato: [incidents/INC-04-custo-sem-erro.md](../../incidents/INC-04-custo-sem-erro.md)

## Reprodução

Ambiente recebido, subido do zero (mesmo preparo e atalho `ask` do [INC-01](INC-01.md)):

```bash
curl -s -X POST localhost:8090/admin/reset
ask tok-daniela "Qual a operadora do plano de saúde?"
ask tok-daniela "As férias coletivas são descontadas do saldo?"
curl -s "localhost:8090/admin/calls?last=10"
```

## Observado

Execução de 2026-12-17 (`/admin/calls`, mais recente primeiro):

```
{'task': 'answer', 'input_tokens': 1643, 'cached_tokens': 0, 'output_tokens': 41, 'cost_usd': 0.0045175, 'duration_ms': 1368}
{'task': 'embed',  'input_tokens': 12,   'cached_tokens': 0, ...}
{'task': 'answer', 'input_tokens': 1645, 'cached_tokens': 0, 'output_tokens': 35, 'cost_usd': 0.0044625, 'duration_ms': 1309}
{'task': 'embed',  'input_tokens': 9,    'cached_tokens': 0, ...}
```

- Duas chamadas `answer` seguidas, com cerca de 1.640 tokens de entrada cada, e **`cached_tokens = 0`** nas duas. O system prompt (o manual de atendimento) é praticamente igual nas duas, mas o provider não reaproveita nada.
- [`app/CHANGELOG.md`](../../app/CHANGELOG.md), entrada de **2026-08-12**: "O assistente passa a receber a data e a hora atuais **no início** das instruções do modelo." É a data em que o custo diário saltou de US$ 1,59 para US$ 5,43, com o mesmo volume de chamadas.

A conta confirma a ordem de grandeza. O provider cobra US$ 2,50/M de entrada, US$ 0,25/M de entrada lida do cache e US$ 10,00/M de saída. Com cerca de 1.408 tokens de prefixo reaproveitados (o manual, arredondado em blocos de 128), uma chamada custaria cerca de US$ 0,00135, contra os US$ 0,0045 observados: **cerca de 3,3 vezes**, a mesma razão da fatura (5,43 / 1,59 ≈ 3,4). A latência também cai, porque tokens lidos do cache não pagam os 0,4 ms por token: é o "ficou um pouco mais lento" do relato.

## Causa

Os links desta seção apontam para o código recebido, no commit base `465b4ef`.

[`app/assistant/prompt.py:66-68`](https://github.com/rfaguiar/desafio-arquitetura-era-ia-2/blob/465b4efc19c37871ea71ff9b55c522fb255d4180/app/assistant/prompt.py#L66-L68):

```python
def system_prompt() -> str:
    now = datetime.now(BRT).isoformat()
    return f"Data e hora atual: {now}\n\n{MANUAL}"
```

O cache de prompt do provider é por **match de prefixo**: a partir de 1.024 tokens em comum com uma chamada recente, a entrada repetida custa 10% do preço. A data e a hora, com segundos e microssegundos, são a primeira coisa do system prompt. Duas chamadas diferem já nos primeiros caracteres, e o prefixo em comum é praticamente zero: o manual inteiro, de cerca de 1.440 tokens, passa a ser cobrado a preço cheio em toda chamada.

## Correção

ADR: [0003: system prompt com prefixo estável](../adr/0003-system-prompt-com-prefixo-estavel.md).

- [`app/assistant/prompt.py`](../../app/assistant/prompt.py): `system_prompt()` passa a ser `MANUAL` + `Data e hora atual: <iso>` no fim. O modelo continua recebendo a data e a hora em toda chamada.
- Medido depois da correção: chamada `answer` com `input_tokens=1709` e `cached_tokens=1408`, US$ 0,0016 (antes, US$ 0,0045 com `cached_tokens=0`).
- Testes unitários: [`app/tests/test_prompt.py`](../../app/tests/test_prompt.py) (`StablePrefixTest`).

## Itens da suíte

- `inc04-prefixo-cache`: FAIL na baseline `v1-baseline`
