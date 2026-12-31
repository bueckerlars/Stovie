import type { ImportInput } from '$lib/api';

/** Spec 8.1: at most 10 files per import. */
export const MAX_SHARED_FILES = 10;
/** Text around a shared link up to this length is treated as decoration of the link. */
const LINK_TEXT_SLACK = 200;
const LINK = /https?:\/\/[^\s<>"]+/;

type Shared = { title?: string | null; text?: string | null; url?: string | null; files?: File[] };

/** Reads a share target form (`title`, `text`, `url`, `files`) or the bookmarklet's query. */
export function readShared(source: FormData | Pick<URLSearchParams, 'get'>): Shared {
  const value = (key: string) => {
    const v = source.get(key);
    return typeof v === 'string' ? v : null;
  };
  const files =
    source instanceof FormData
      ? source.getAll('files').filter((f): f is File => f instanceof File && f.size > 0)
      : [];
  return { title: value('title'), text: value('text'), url: value('url'), files };
}

/**
 * What to import from a share: files win; else a link from `url`, or from `text` when the rest of the
 * text is short (Chrome and Instagram put the link there); else the text. Null when nothing is usable.
 */
export function toSubmission({ title, text, url, files }: Shared): ImportInput | null {
  if (files?.length) return { files };
  const fromText = text?.match(LINK)?.[0].replace(/[.,;:!?)\]]+$/, ''); // sentence punctuation
  const link = url?.trim() || fromText || '';
  const rest = (text ?? '').replace(link, '').trim();
  if (/^https?:\/\/\S+$/.test(link) && (url?.trim() || rest.length < LINK_TEXT_SLACK)) {
    return { url: link };
  }
  const body = [title, text]
    .map((s) => s?.trim())
    .filter(Boolean)
    .join('\n\n');
  return body ? { text: body } : null;
}
