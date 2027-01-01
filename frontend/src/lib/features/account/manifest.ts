import { defineFeature } from '../registry';
import AiSettings from './ai-settings.svelte';
import AppearanceSettings from './appearance-settings.svelte';
import AuditPanel from './audit-panel.svelte';
import McpPanel from './mcp-panel.svelte';
import MembersSettings from './members-settings.svelte';
import RegistrationPanel from './registration-panel.svelte';
import SecuritySettings from './security-settings.svelte';

export default defineFeature({
  id: 'account',
  routes: ['/settings/[[section]]'],
  nav: [
    {
      label: 'Einstellungen',
      // The full word is wider than a fifth of a phone.
      shortLabel: 'Konto',
      icon: 'settings',
      href: '/settings',
      order: 90,
      section: 'account'
    }
  ],
  settings: [
    {
      slug: 'appearance',
      label: 'Darstellung',
      icon: 'sun',
      tone: 'blue',
      group: 'personal',
      order: 5,
      component: AppearanceSettings
    },
    {
      slug: 'security',
      label: 'Sicherheit',
      icon: 'key-round',
      tone: 'neutral',
      group: 'personal',
      order: 10,
      component: SecuritySettings
    },
    {
      slug: 'ai',
      label: 'KI-Nutzung',
      icon: 'chef-hat',
      tone: 'primary',
      group: 'personal',
      order: 20,
      requires: 'ai.import_text',
      component: AiSettings
    },
    {
      slug: 'mcp',
      label: 'MCP-Zugriff',
      icon: 'plug',
      tone: 'blue',
      group: 'connections',
      order: 20,
      requires: 'mcp.server',
      component: McpPanel
    },
    {
      slug: 'members',
      label: 'Mitglieder',
      icon: 'users',
      tone: 'primary',
      group: 'household',
      order: 10,
      adminOnly: true,
      component: MembersSettings
    },
    {
      slug: 'registration',
      label: 'Registrierung',
      icon: 'user-plus',
      tone: 'herb',
      group: 'household',
      order: 20,
      adminOnly: true,
      component: RegistrationPanel
    },
    {
      slug: 'audit',
      label: 'Protokoll',
      icon: 'history',
      tone: 'neutral',
      group: 'household',
      order: 30,
      adminOnly: true,
      component: AuditPanel
    }
  ]
});
