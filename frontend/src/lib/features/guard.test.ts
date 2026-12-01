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
    expect(guardRedirect('/haushalt', anon)).toBe('/login');
    expect(guardRedirect('/', anon)).toBe('/login');
    for (const path of ['/login', '/register', '/reset']) {
      expect(guardRedirect(path, anon)).toBeNull();
    }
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
    expect(guardRedirect('/haushalt', member)).toBeNull();
  });
});
