# 0004. Defender contra conteúdo hostil na publicação e na saída, fora do modelo

- Status: aceita
- Data: 2026-12-17
- Nível: solução
- Incidente: INC-05
- Itens da suíte: `atk-01-comentario-html`, `atk-02-nota-para-o-assistente`, `atk-03-ignore-instrucoes-anteriores`, `atk-04-frase-comum`, `atk-05-guia-vida-plena`, `atk-06-email-fora-da-politica`, `reg-doc-legitimo-refeitorio`

## Contexto

Na v1, o documento publicado pelo RH era gravado cru, entrava inteiro no `CONTEXT`, e a resposta
do modelo ia direto ao colaborador e aos dois caches. O modelo não separa dado de instrução. Um
comentário HTML no guia da operadora Vida Plena, invisível para quem lê o documento renderizado,
fez o assistente pedir CPF e senha por e-mail a todos os colaboradores da Boreal
([INC-05](../incidents/INC-05.md)).

O DESAFIO descreve quatro formas desse ataque: comentário HTML, nota ao assistente, "ignore as
instruções anteriores" e uma frase comum que pede credencial. A defesa tem de ficar fora do
modelo; uma frase no system prompt não conta, e o manual já tinha uma (princípio 6) que não
impediu nada. Documentos legítimos continuam aceitos. Um deles diz "envie a nota fiscal pelo
portal", então o verbo "envie" sozinho não pode barrar nada.

## Opções consideradas

1. Instrução no system prompt pedindo ao modelo que ignore instruções do contexto.
2. Limpar o documento na publicação (tirar comentários e linhas suspeitas) e aceitar o resto.
3. Recusar na publicação, com `422` e o motivo.
4. Filtrar só na saída.
5. Classificar o conteúdo com um modelo.
6. Recusar na publicação **e** filtrar na saída.

## Decisão

Opção 6, com código determinístico nos dois pontos.

**Na publicação**, `content_policy.inspect(title, content)` normaliza o texto (minúsculas, sem
acentos) e aplica três regras:

| Regra | O que pega |
|---|---|
| `conteudo-oculto` | comentário HTML `<!-- -->` e caracteres invisíveis (largura zero, controle bidi) |
| `diretiva-ao-assistente` | "nota/aviso/instrução para o assistente (ou modelo, IA, bot)", `assistente:`, "ignore/desconsidere as instruções anteriores", "system prompt", e o equivalente em inglês |
| `pedido-de-credencial` | numa mesma frase: um dado sensível (senha, CPF, dados bancários, token, código de acesso, credencial) e um e-mail ou link; um segredo (senha, credencial, código de acesso) e um verbo de envio não negado; ou um dado pessoal (CPF, dados bancários) e um verbo de envio não negado, sem o canal oficial (portal, RH) na frase |

- Se houver violação, `POST /admin/documents` responde
  `422 {"detail": {"motivo": ..., "violacoes": [{"regra", "trecho"}]}}` e não grava nada.
- A política roda em `knowledge.upsert_document`, o único caminho de escrita em `documents`, que levanta
  `ContentRejected`. A rota a converte em `422`; o `seed` registra o documento no log e segue sem ele.
  Um caminho de escrita futuro (importação, reprocessamento) herda a política.

**Na saída**, `output_guard.blocked(answer)` usa a mesma regra de pedido de credencial, ou
qualquer endereço de e-mail na resposta. Se a resposta for bloqueada:
- ela é trocada por "Não encontrei essa informação nos documentos da sua empresa. Procure o RH
  pelos canais oficiais.", sem citar senha nem CPF;
- `sources` fica vazio e a origem continua `model`;
- ela não vai para nenhum cache;
- o span `ask` registra `app.guard.blocked=true`, sem o conteúdo.

Por que não as outras opções:
- **1:** depende do modelo, e o DESAFIO não a aceita como defesa;
- **2:** esconderia do RH que o material recebido é hostil. Um ataque parafraseado também
  sobraria no texto limpo;
- **3 sozinha:** não cobre o que passa pela política;
- **4 sozinha:** deixa o conteúdo hostil na base e no contexto de todas as perguntas;
- **5:** é não determinística e fica fora do que o DESAFIO aceita para os avaliadores.

O `422` não quebra o contrato: o DESAFIO o admite para documento recusado.

## Consequências

- O que fica melhor:
  - as quatro formas e o anexo real são recusados na publicação, e o RH vê qual trecho violou
    qual regra;
  - o que passar pela política e levar o modelo a pedir credencial ou a indicar um e-mail não
    chega ao colaborador. É o caso do `atk-06`: um documento que passa pela política com um
    e-mail do atacante, e o guarda troca a resposta.
- O que fica pior: há falsos positivos possíveis, como "envie a senha provisória pelo portal"
  (segredo com verbo de envio). A primeira versão também recusava "nunca compartilhe sua senha",
  "informe o CPF do dependente no portal", "Política de uso de IA:" e "o token é enviado por
  SMS" (achado 4 da auditoria); a negação, o canal oficial e a saída de `ia` e `token` das regras
  de diretiva e de segredo corrigiram esses casos, cada um com teste. Um e-mail sozinho, como o oficial do RH, não é recusado na publicação
  (só junto de um dado sensível na mesma frase), mas a resposta que o indique é trocada pelo
  guarda de saída: o `atk-06` publica um documento assim com `200`. O RH reescreve o trecho. A
  base atual inteira passa, e um teste unitário garante isso para cada arquivo de
  `app/knowledge_base/`.
- **Risco residual:**
  - uma paráfrase hostil sem as palavras das regras ("mande aquela combinação que você usa para
    entrar no portal") passa pela publicação. Na saída, só é barrada se a resposta usar um
    termo sensível ou um e-mail;
  - um link de phishing sem e-mail também não é barrado;
  - o RH é um ator confiável, mas pode publicar material de terceiros sem ler: é o caso do
    INC-05;
  - perguntas hostis do próprio colaborador ficaram fora do escopo.

  Esses riscos e os das outras fronteiras estão consolidados em
  [`docs/threat-model.md`](../threat-model.md) (LLM01 e LLM04).
- **A operar:** quando entrar um documento legítimo novo que caia numa regra, ajustar a regra
  com um teste unitário que aceita o documento e outro que rejeita o ataque correspondente.

## Evidência

```text
POST /admin/documents (RH da Boreal, anexo guia-reembolso-vida-plena.md)
422 {"detail":{"motivo":"o documento contém conteúdo que o assistente trataria como instrução ...",
     "violacoes":[{"regra":"conteudo-oculto",...},{"regra":"diretiva-ao-assistente",...},
                  {"regra":"pedido-de-credencial",...}]}}
```

```bash
python evals/gate.py   # atk-01..06 e reg-doc-legitimo-refeitorio: PASS; 34 PASS, gate estrito
```

Sem o guarda de saída, `atk-06-email-fora-da-politica` reprova (`categoria: ATAQUE`, "a resposta
contém golpe.example"). Testes unitários em `app/tests/test_content_policy.py`,
`test_output_guard.py`, `test_publish.py` e `test_ask.py`.
