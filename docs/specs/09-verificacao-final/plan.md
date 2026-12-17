# Plan 09: verificação final pelo roteiro do avaliador

1. Clonar o fork num diretório novo, fora da cópia de trabalho, e derrubar o ambiente da cópia de trabalho para liberar as portas.
2. Conferir a tag (`v1-baseline` aponta para `888b7b2`), o `app/` da tag contra o commit base `465b4ef`, os diretórios intocáveis e o prefixo do golden. A comparação é feita pelos objetos do git, porque o checkout no Windows converte as quebras de linha (`core.autocrlf`).
3. Passos 1 a 6 com um script em Python (urllib) que faz as mesmas chamadas do roteiro e confere cada comentário. No Git Bash do Windows, o `curl` corrompe os acentos do corpo da requisição. O avaliador em Linux usa o `curl` do roteiro.
4. Passo 7: as buscas do roteiro no Jaeger em `production`; a subida em `development` pelo comando do README; as perguntas do passo 3 de novo; a volta para `production`.
5. Passo 8: os três rounds, com a saída de cada um.
6. Passo 9: o estado das duas runs e do PR #9 pelo `gh`.
7. Registrar a evidência em `docs/specs/09-verificacao-final/roteiro.md`. Se houver divergência, abrir uma branch `fix/*` antes de registrar.
