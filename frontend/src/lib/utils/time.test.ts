import { describe, expect, it } from 'vitest';
import { describeUserAgent, relativeTime } from './time';

describe('time helpers', () => {
  const now = Date.parse('2026-11-30T12:00:00Z');
  it('formats relative times in German', () => {
    expect(relativeTime('2026-11-28T12:00:00Z', now)).toBe('vorgestern');
    expect(relativeTime('2026-12-06T13:00:00Z', now)).toBe('in 6 Tagen');
    expect(relativeTime('2026-11-30T12:00:20Z', now)).toBe('jetzt');
  });
  it('describes a user agent', () => {
    expect(
      describeUserAgent('Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) Chrome/120 Safari/537')
    ).toBe('Chrome auf macOS');
    expect(describeUserAgent('curl/8')).toBe('Unbekanntes Gerät');
  });
});
