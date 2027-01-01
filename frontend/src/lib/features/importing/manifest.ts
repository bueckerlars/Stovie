import { defineFeature } from '../registry';
import CaptureListener from './capture-listener.svelte';
import CaptureSettings from './capture-settings.svelte';
import ImportMenuItem from './import-menu-item.svelte';
import ImportUrlDialog from './import-url-dialog.svelte';
import OpenImportsDialog from './open-imports-dialog.svelte';
import OpenImportsMenuItem from './open-imports-menu-item.svelte';
import RecipeSources from './recipe-sources.svelte';
import SourcePanel from './source-panel.svelte';

export default defineFeature({
  id: 'importing',
  requires: 'recipes.import_url',
  routes: ['/import'],
  slots: {
    'collection.create': [
      { label: 'Von Link importieren', order: 10, component: ImportMenuItem },
      { label: 'Offene Importe', order: 19, component: OpenImportsMenuItem }
    ],
    'collection.overlays': [
      { label: 'Import-Dialog', order: 10, component: ImportUrlDialog },
      { label: 'Offene-Importe-Dialog', order: 19, component: OpenImportsDialog },
      { label: 'Einfügen und Ablegen', order: 20, component: CaptureListener }
    ],
    'recipe.form.aside': [{ label: 'Original', order: 10, component: SourcePanel }],
    'recipe.detail.aside': [{ label: 'Original', order: 10, component: RecipeSources }]
  },
  settings: [
    {
      slug: 'import',
      label: 'Import',
      icon: 'smartphone',
      tone: 'herb',
      group: 'recipes',
      order: 10,
      component: CaptureSettings
    }
  ]
});
