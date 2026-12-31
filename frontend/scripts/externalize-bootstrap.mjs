// The backend sends `default-src 'self'` (no inline scripts). SvelteKit's static output inlines a small
// bootstrap script into index.html; move it to a file so the strict CSP stays unchanged.
// The name carries a content hash: a cached copy of the last release would start the old app.
import { createHash } from 'node:crypto';
import { readFileSync, writeFileSync } from 'node:fs';

const file = 'build/index.html';
const html = readFileSync(file, 'utf8');
const match = html.match(/<script>([\s\S]*?)<\/script>/);
if (!match) throw new Error('no inline bootstrap script found in ' + file);
const hash = createHash('sha256').update(match[1]).digest('hex').slice(0, 8);
const path = `_app/immutable/bootstrap.${hash}.js`;
writeFileSync(`build/${path}`, match[1]);
writeFileSync(file, html.replace(match[0], `<script src="/${path}"></script>`));
