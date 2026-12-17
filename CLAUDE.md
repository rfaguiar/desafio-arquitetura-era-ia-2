# CLAUDE.md

As instruções do projeto vivem em `AGENTS.md`, que é a fonte única para todos
os agentes. Este arquivo apenas o importa para o Claude Code.

@AGENTS.md

## Skills no Claude Code

As skills ficam em `.agents/skills/`. O Claude Code as lê de `.claude/skills/`,
que contém somente links locais (ignorados pelo Git) gerados por:

```bash
node scripts/sync-claude-skills.mjs
```

Execute o comando após clonar o repositório ou ao adicionar, renomear ou
remover uma skill, e reinicie a sessão do Claude Code para recarregá-las.
