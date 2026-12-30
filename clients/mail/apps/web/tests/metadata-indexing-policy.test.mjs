import { readFileSync } from 'node:fs';
import { test } from 'node:test';
import assert from 'node:assert/strict';
import ts from 'typescript';

const read = (p) => readFileSync(new URL(p, import.meta.url), 'utf8');
function metadata(relative) {
  const source = ts.createSourceFile(relative, read(relative), ts.ScriptTarget.Latest, true, ts.ScriptKind.TSX);
  assert.equal(source.parseDiagnostics.length, 0);
  for (const statement of source.statements) {
    if (!ts.isVariableStatement(statement) || !statement.modifiers?.some(m => m.kind === ts.SyntaxKind.ExportKeyword)) continue;
    for (const d of statement.declarationList.declarations) {
      if (ts.isIdentifier(d.name) && d.name.text === 'metadata') return d.initializer;
    }
  }
  return undefined;
}
function field(node, key) {
  if (!node || !ts.isObjectLiteralExpression(node)) return undefined;
  const matches = node.properties.filter(p => ts.isPropertyAssignment(p) && p.name.getText().replace(/^['"]|['"]$/g, '') === key);
  assert.ok(matches.length <= 1, `duplicate metadata field ${key}`);
  return matches[0]?.initializer;
}
const app = '../src/app/';
test('authenticated app metadata does not advertise indexing and preserves canonical URLs', () => {
  const root = metadata(app + 'layout.tsx');
  assert.equal(field(field(root, 'robots'), 'index')?.kind, ts.SyntaxKind.FalseKeyword);
  assert.match(field(root, 'metadataBase').getText(), /^new URL\(MAIL_SITE_URL\)$/);
  assert.equal(field(field(root, 'alternates'), 'canonical')?.text, '/');
  assert.equal(field(field(metadata(app + 'welcome/page.tsx'), 'alternates'), 'canonical')?.text, '/welcome');
  assert.match(read('../public/robots.txt'), /User-agent:\s*\*\s*\r?\nDisallow:\s*\/\s*(?:\r?\n|$)/);
  for (const route of ['(mail)/layout.tsx', 'settings/layout.tsx']) {
    const robots = field(metadata(app + route), 'robots');
    if (robots) assert.equal(field(robots, 'index')?.kind, ts.SyntaxKind.FalseKeyword);
  }
});
