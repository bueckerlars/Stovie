import { describe, expect, it } from 'vitest';
import { defineFeature, navItems, settingsEntries, slotEntries } from './registry';

const base = defineFeature({
  id: 'base',
  routes: [],
  nav: [{ label: 'B', icon: 'plus', href: '/b', order: 20 }]
});
const gated = defineFeature({
  id: 'gated',
  requires: 'playground',
  routes: [],
  nav: [{ label: 'A', icon: 'heart', href: '/a', order: 10 }],
  slots: { 'recipe.detail.tabs': [{ label: 'Tab', component: (() => {}) as never }] }
});

describe('feature registry', () => {
  it('hides features whose capability is missing and sorts by order', () => {
    expect(navItems([base, gated], {}).map((i) => i.label)).toEqual(['B']);
    expect(navItems([base, gated], { playground: true }).map((i) => i.label)).toEqual(['A', 'B']);
    expect(slotEntries([gated], 'recipe.detail.tabs', {})).toHaveLength(0);
    expect(slotEntries([gated], 'recipe.detail.tabs', { playground: true })).toHaveLength(1);
  });

  it('offers settings by capability and role', () => {
    const entry = (slug: string, order: number, rest = {}) => ({
      slug,
      label: slug,
      icon: 'plus' as const,
      tone: 'herb' as const,
      group: 'personal' as const,
      order,
      component: (() => {}) as never,
      ...rest
    });
    const feature = defineFeature({
      id: 'settings',
      routes: [],
      settings: [
        entry('members', 30, { adminOnly: true }),
        entry('mcp', 20, { requires: 'mcp.server' }),
        entry('security', 10)
      ]
    });
    const slugs = (capabilities: Record<string, boolean>, isAdmin: boolean) =>
      settingsEntries([feature], capabilities, isAdmin).map((e) => e.slug);
    expect(slugs({}, false)).toEqual(['security']);
    expect(slugs({ 'mcp.server': true }, false)).toEqual(['security', 'mcp']);
    expect(slugs({}, true)).toEqual(['security', 'members']);
  });
});
