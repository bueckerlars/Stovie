import type { Capabilities } from '$lib/api';

/** Reactive copy of /api/v1/system/capabilities, filled by the root layout. */
export const capabilities = $state<{ current: Capabilities }>({ current: {} });
