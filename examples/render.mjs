import { readFileSync, readdirSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { resolve } from 'node:path';

export const source = fileURLToPath(new URL('./us_factors.py', import.meta.url));

/** @param {string} python */
export function formulas(python) {
 const expressions = new Map();
 for (const [, name, rhs] of python.matchAll(/^(\w+) = (.+)$/gm)) expressions.set(name, rhs);
 /** @param {string} name */
 function expression(name) {
  const value = expressions.get(name);
  if (!value) throw new Error(`Unknown US formula: ${name}`);
  return value;
 }
 /** @param {string} markdown */
 return function render(markdown) {
  // Website templates select individual expressions. Installed skills keep complete Python.
  return markdown.replace(/\{\{us\.(\w+)\}\}/g, (_, name) => expression(name))
   .replace(/<!-- us: (.*?) -->\r?\n```python\r?\n[\s\S]*?\r?\n```/g, (block, names) => {
    const pending = new Set(String(names).split(' '));
    const output = String(block).replace(/^(\w+) = .+$/gm, (line, name) =>
     pending.delete(name) ? `${name} = ${expression(name)}` : line);
    if (pending.size) throw new Error(`Missing assignments: ${[...pending].join(', ')}`);
    return output;
   });
 };
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
 const render = formulas(readFileSync(source, 'utf8'));
 const dir = new URL('../skills/finlab/', import.meta.url);
 for (const name of readdirSync(dir).filter(name => name.endsWith('.md'))) {
  const path = new URL(name, dir);
  const text = readFileSync(path, 'utf8');
  const output = render(text);
  if (output === text) continue;
  if (process.argv.includes('--write')) writeFileSync(path, output);
  else throw new Error(`Stale formulas in ${name}. Run node examples/render.mjs --write`);
 }
}
