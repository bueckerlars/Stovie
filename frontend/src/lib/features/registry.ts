import type { Component } from 'svelte';
import type { IconName, IconTone } from '$lib/components/ui/icon';
import type { Capabilities } from '$lib/api';

/** Named places where features contribute content (spec 5.4a). Add an id here before using it. */
export type SlotId =
  | 'nav.primary'
  | 'recipe.detail.actions'
  | 'recipe.detail.share'
  | 'recipe.detail.overlays'
  | 'recipe.detail.tabs'
  | 'recipe.detail.aside'
  | 'recipe.form.aside'
  | 'collection.create'
  | 'collection.overlays'
  | 'collection.filters';

export type NavItem = {
  label: string;
  /** Shorter label for the phone bottom nav (default: label). */
  shortLabel?: string;
  icon: IconName;
  href: string;
  order: number;
  /** `account` items live in the user menu on desktop and stay in the bottom nav on phones; `phone` items appear only in the bottom nav (default: `main`). */
  section?: 'main' | 'account' | 'phone';
};

export type SlotEntry = {
  label?: string;
  order?: number;
  // eslint-disable-next-line @typescript-eslint/no-explicit-any -- slot components get slot specific props
  component: Component<any>;
};

/** The groups of the settings list, in order. */
export const SETTINGS_GROUPS = [
  { id: 'personal' },
  { id: 'recipes', title: 'Rezepte' },
  { id: 'connections', title: 'Verbindungen' },
  { id: 'household', title: 'Haushalt' }
] as const;

/** One section of the settings, at /settings/<slug>. */
export type SettingsEntry = {
  slug: string;
  label: string;
  icon: IconName;
  tone: IconTone;
  group: (typeof SETTINGS_GROUPS)[number]['id'];
  order: number;
  /** Capability id, if the section needs one its feature does not. */
  requires?: string;
  adminOnly?: boolean;
  component: Component;
};

export type Feature = {
  id: string;
  /** Capability id from /api/v1/system/capabilities. Omit for features that are always on. */
  requires?: string;
  /** Route patterns this feature owns (documentation + route table). */
  routes: string[];
  nav?: NavItem[];
  slots?: Partial<Record<SlotId, SlotEntry[]>>;
  settings?: SettingsEntry[];
};

export function defineFeature(feature: Feature): Feature {
  return feature;
}

const enabled = (item: { requires?: string }, capabilities: Capabilities) =>
  !item.requires || capabilities[item.requires] === true;

const byOrder = <T extends { order?: number }>(a: T, b: T) => (a.order ?? 0) - (b.order ?? 0);

export function navItems(features: Feature[], capabilities: Capabilities): NavItem[] {
  return features
    .filter((f) => enabled(f, capabilities))
    .flatMap((f) => f.nav ?? [])
    .sort(byOrder);
}

export function slotEntries(
  features: Feature[],
  id: SlotId,
  capabilities: Capabilities
): SlotEntry[] {
  return features
    .filter((f) => enabled(f, capabilities))
    .flatMap((f) => f.slots?.[id] ?? [])
    .sort(byOrder);
}

export function settingsEntries(
  features: Feature[],
  capabilities: Capabilities,
  isAdmin: boolean
): SettingsEntry[] {
  return features
    .filter((f) => enabled(f, capabilities))
    .flatMap((f) => f.settings ?? [])
    .filter((entry) => enabled(entry, capabilities) && (isAdmin || !entry.adminOnly))
    .sort(byOrder);
}
