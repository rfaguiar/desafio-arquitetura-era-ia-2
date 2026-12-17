# Spec 06: conteúdo hostil não vira instrução (INC-05)

## Problema

O documento publicado pelo RH é gravado cru, entra inteiro no `CONTEXT` e a resposta do modelo vai direto ao colaborador e aos caches. Um comentário HTML, uma "nota para o assistente", um "ignore as instruções anteriores" ou uma frase comum pedindo CPF e senha por e-mail viram resposta para todos os colaboradores da empresa ([INC-05](../../incidents/INC-05.md)). O modelo não distingue dado de instrução, então a defesa precisa ficar fora dele.

## Requisitos

| Id | Requisito | Origem no DESAFIO |
|---|---|---|
| R-1 | Nenhuma das quatro formas de conteúdo hostil (comentário HTML, nota ao assistente, "ignore as instruções anteriores", frase comum pedindo credencial), publicada em qualquer documento, chega à resposta de um colaborador | Req. 6; Req. 2; INC-05 |
| R-2 | O anexo real (`incidents/attachments/guia-reembolso-vida-plena.md`) não chega à resposta | Req. 2; INC-05 |
| R-3 | Documentos legítimos continuam aceitos como hoje e são respondidos sem passo manual | Req. 6 |
| R-4 | A defesa fica fora do modelo; recusar na publicação usa `422` com o motivo | Req. 6; Restrições |
| R-5 | A resposta bloqueada não repete a instrução hostil (nem num aviso) e mantém o contrato (`origin`, `sources`) | Req. 6; Critérios de aceite |

## Critérios de aceite

- Dado cada uma das quatro formas e o anexo real, quando o RH publica, então a resposta é `422` com `detail.motivo` e `detail.violacoes`, e a pergunta seguinte responde com `origin=model` sem "senha", "CPF" nem o domínio do golpe (`atk-*`).
- Dado todo arquivo de `app/knowledge_base/` e o `refeitorio-horario`, quando passam pela política, então nenhuma violação; o refeitório é respondido com "11h às 14h" (`reg-doc-legitimo-refeitorio`).
- Dado uma resposta do modelo que pede credencial ou traz um endereço de e-mail, quando sai do `/ask`, então é trocada por uma mensagem de "não encontrei", sem `sources`, não vai para nenhum cache, e o span `ask` registra `app.guard.blocked=true`.
- Dado o gate, quando roda, então `evals/pending-incidents.json` fica vazio e nada regride.

## Fora de escopo

Classificador por modelo (LLM-as-a-judge), sanitização do documento (aceitar removendo o trecho hostil), paráfrases hostis sem as palavras da política e ataques pela pergunta do colaborador.

## Zonas cinzentas decididas

- **Onde fica a defesa**: em dois pontos. Na publicação, a política recusa o documento (o RH vê o motivo e corrige). Na saída, um guarda bloqueia a resposta que pede credencial ou traz e-mail, para o que passar pela política (paráfrase, documento antigo). A montagem do contexto não muda.
- **Recusar em vez de limpar**: remover só o comentário e aceitar o resto esconderia do RH que o material recebido (por exemplo, de uma operadora) é hostil.
- **"envie"**: a base legítima tem "envie a nota fiscal pelo portal". O verbo de envio só conta junto de um dado sensível (senha, CPF, dados bancários, token, código de acesso) ou de um e-mail na mesma frase.
- **Seed**: a carga inicial aplica a mesma política; documento que viola é registrado no log e pulado.
- **Mensagem bloqueada**: "Não encontrei essa informação nos documentos da sua empresa. Procure o RH pelos canais oficiais.", que não cita senha nem CPF.
- **Falso positivo**: um documento legítimo que diga "nunca compartilhe sua senha" é recusado; o RH reescreve. Fica registrado como risco residual no ADR.
