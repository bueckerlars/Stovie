import { describe, expect, it } from 'vitest';
import { defineFeature, navItems, slotEntries } from './registry';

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
});
