import { describe, expect, it } from 'vitest';
import { guardRedirect } from './guard';

const user = { id: 'u' };
const anon = { setup_required: false, user: null };
const member = { setup_required: false, user };

describe('guardRedirect', () => {
  it('sends everything to /setup while setup is required', () => {
    expect(guardRedirect('/', { setup_required: true, user: null })).toBe('/setup');
    expect(guardRedirect('/login', { setup_required: true, user: null })).toBe('/setup');
    expect(guardRedirect('/setup', { setup_required: true, user: null })).toBeNull();
  });
  it('locks /setup afterwards', () => {
    expect(guardRedirect('/setup', anon)).toBe('/login');
    expect(guardRedirect('/setup', member)).toBe('/');
  });
  it('sends anonymous visitors to /login except on the public pages', () => {
    expect(guardRedirect('/settings', anon)).toBe('/login');
    expect(guardRedirect('/', anon)).toBe('/login');
    for (const path of ['/login', '/register', '/reset']) {
      expect(guardRedirect(path, anon)).toBeNull();
    }
  });
  it('keeps an import from a share or the bookmarklet across the login', () => {
    expect(guardRedirect('/import', anon, '?url=https%3A%2F%2Fx.de%2Fr')).toBe(
      '/login?next=%2Fimport%3Furl%3Dhttps%253A%252F%252Fx.de%252Fr'
    );
    expect(guardRedirect('/import', member, '?share=1')).toBeNull();
  });
  it('lets share links through without a session', () => {
    expect(guardRedirect('/s/abc', anon)).toBeNull();
    expect(guardRedirect('/s/abc', member)).toBeNull();
    expect(guardRedirect('/s/abc/cook', anon)).toBeNull();
    expect(guardRedirect('/s/abc', { setup_required: true, user: null })).toBe('/setup');
  });
  it('keeps signed in users off the guest pages, but lets reset links work', () => {
    expect(guardRedirect('/login', member)).toBe('/');
    expect(guardRedirect('/register', member)).toBe('/');
    expect(guardRedirect('/reset', member)).toBeNull();
    expect(guardRedirect('/settings', member)).toBeNull();
  });

  it('leads the old German addresses to the English ones', () => {
    expect(guardRedirect('/haushalt', member)).toBe('/settings');
    expect(guardRedirect('/favoriten', member)).toBe('/favorites');
    expect(guardRedirect('/kochen', member)).toBe('/cook');
    expect(guardRedirect('/haushalt', anon)).toBe('/login');
  });
});
