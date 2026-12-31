import { defineFeature } from '../registry';
import ImportPdfDialog from './import-pdf-dialog.svelte';
import PdfMenuItem from './pdf-menu-item.svelte';

export default defineFeature({
  id: 'importing.pdf',
  requires: 'ai.import_pdf',
  routes: [],
  slots: {
    'collection.create': [{ label: 'Aus PDF', order: 13, component: PdfMenuItem }],
    'collection.overlays': [{ label: 'PDF-Import-Dialog', order: 13, component: ImportPdfDialog }]
  }
});
