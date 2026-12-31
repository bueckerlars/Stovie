import { describe, expect, it } from 'vitest';
import { readShared, toSubmission } from './share-payload';

const form = (fields: Record<string, string>, files: File[] = []) => {
  const f = new FormData();
  Object.entries(fields).forEach(([k, v]) => f.append(k, v));
  files.forEach((file) => f.append('files', file));
  return f;
};
const photo = (name = 'a.jpg') => new File(['x'], name, { type: 'image/jpeg' });

describe('toSubmission', () => {
  it.each([
    [
      'Chrome: title plus link in text',
      form({ title: 'Omas Apfelkuchen', text: 'https://koch.example/r/1' }),
      { url: 'https://koch.example/r/1' }
    ],
    [
      'Instagram: link with a short caption',
      form({ text: 'Schau mal: https://www.instagram.com/p/abc/?igsh=xyz.' }),
      { url: 'https://www.instagram.com/p/abc/?igsh=xyz' }
    ],
    [
      'the url field wins',
      form({ url: 'https://x.de/r', text: 'egal' }),
      { url: 'https://x.de/r' }
    ],
    [
      'WhatsApp: a recipe as text, with a link at the end',
      form({ text: `Pfannkuchen\n${'200 g Mehl, 3 Eier, Milch. '.repeat(10)}https://x.de` }),
      { text: `Pfannkuchen\n${'200 g Mehl, 3 Eier, Milch. '.repeat(10)}https://x.de` }
    ],
    ['plain text', form({ title: 'Notiz', text: '200 g Mehl' }), { text: 'Notiz\n\n200 g Mehl' }],
    ['photos win over text', form({ text: 'https://x.de' }, [photo(), photo('b.jpg')]), 'files'],
    ['nothing', form({}), null],
    [
      'bookmarklet query',
      new URLSearchParams('url=https%3A%2F%2Fx.de%2Fr%3Fa%3D1'),
      { url: 'https://x.de/r?a=1' }
    ],
    ['not a web link', new URLSearchParams('url=javascript%3Aalert(1)'), null]
  ])('%s', (_, source, expected) => {
    const got = toSubmission(readShared(source));
    if (expected === 'files') expect(got && 'files' in got && got.files.length).toBe(2);
    else expect(got).toEqual(expected);
  });
});
