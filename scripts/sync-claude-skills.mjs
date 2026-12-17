import { existsSync, lstatSync, mkdirSync, readdirSync, readlinkSync, rmSync, symlinkSync } from 'node:fs';
import { join, relative, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

// Expõe as skills de .agents/skills (fonte de verdade) em .claude/skills,
// onde o Claude Code as descobre. Cria links, nunca cópias, para evitar deriva.
const repositoryRoot = fileURLToPath(new URL('..', import.meta.url));
const sourceRoot = join(repositoryRoot, '.agents', 'skills');
const targetRoot = join(repositoryRoot, '.claude', 'skills');
const isWindows = process.platform === 'win32';

if (!existsSync(sourceRoot)) {
  console.log('Nenhuma skill em .agents/skills; nada a sincronizar.');
  process.exit(0);
}

const skills = readdirSync(sourceRoot, { withFileTypes: true })
  .filter((entry) => entry.isDirectory() && existsSync(join(sourceRoot, entry.name, 'SKILL.md')))
  .map((entry) => entry.name);

mkdirSync(targetRoot, { recursive: true });

let linked = 0;
for (const name of skills) {
  const source = join(sourceRoot, name);
  const target = join(targetRoot, name);
  const stats = lstatSync(target, { throwIfNoEntry: false });

  if (stats?.isSymbolicLink()) {
    if (resolve(targetRoot, readlinkSync(target)) === source) continue;
    rmSync(target);
  } else if (stats) {
    console.warn(`Ignorado: .claude/skills/${name} existe e não é link; remova-o para sincronizar.`);
    continue;
  }

  // Junction no Windows dispensa privilégio de administrador ou Developer Mode.
  if (isWindows) symlinkSync(source, target, 'junction');
  else symlinkSync(relative(targetRoot, source), target, 'dir');
  linked += 1;
}

let removed = 0;
for (const entry of readdirSync(targetRoot, { withFileTypes: true })) {
  if (!skills.includes(entry.name) && entry.isSymbolicLink()) {
    rmSync(join(targetRoot, entry.name));
    removed += 1;
  }
}

console.log(
  `Skills do Claude Code: ${skills.length} disponíveis, ${linked} vinculadas, ${removed} removidas.`,
);
