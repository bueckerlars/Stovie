import type { Component } from 'svelte';
import type { IconName } from '$lib/components/ui/icon';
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
  | 'collection.filters'
  | 'settings.sections';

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

export type Feature = {
  id: string;
  /** Capability id from /api/v1/system/capabilities. Omit for features that are always on. */
  requires?: string;
  /** Route patterns this feature owns (documentation + route table). */
  routes: string[];
  nav?: NavItem[];
  slots?: Partial<Record<SlotId, SlotEntry[]>>;
};

export function defineFeature(feature: Feature): Feature {
  return feature;
}

const enabled = (feature: Feature, capabilities: Capabilities) =>
  !feature.requires || capabilities[feature.requires] === true;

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
