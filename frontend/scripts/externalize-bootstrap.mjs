// The backend sends `default-src 'self'` (no inline scripts). SvelteKit's static output inlines a small
// bootstrap script into index.html; move it to a file so the strict CSP stays unchanged.
import { readFileSync, writeFileSync } from 'node:fs';

const file = 'build/index.html';
const html = readFileSync(file, 'utf8');
const match = html.match(/<script>([\s\S]*?)<\/script>/);
if (!match) throw new Error('no inline bootstrap script found in ' + file);
writeFileSync('build/_app/bootstrap.js', match[1]);
writeFileSync(file, html.replace(match[0], '<script src="/_app/bootstrap.js"></script>'));
