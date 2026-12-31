<script lang="ts">
  import { capabilities } from '../capabilities.svelte';
  import { imageImportDialog, pdfImportDialog } from './import-state.svelte';

  // Ctrl+V of a screenshot and images or a PDF dropped anywhere on the collection open the import.
  const canRead = $derived(
    capabilities.current['ai.import_image'] === true ||
      capabilities.current['ai.import_pdf'] === true
  );

  /** Opens the PDF or photo dialog with the files. False if none fits or no model reads them. */
  function open(files: File[]): boolean {
    // Over another dialog, only the one that takes the files may stay.
    const busy = !!document.querySelector('[role="dialog"]');
    const pdf = files.find((f) => f.type === 'application/pdf');
    if (pdf && capabilities.current['ai.import_pdf'] && (!busy || pdfImportDialog.open)) {
      pdfImportDialog.files = [pdf];
      pdfImportDialog.open = true;
      return true;
    }
    const images = files.filter((f) => f.type.startsWith('image/'));
    if (
      images.length &&
      capabilities.current['ai.import_image'] &&
      (!busy || imageImportDialog.open)
    ) {
      imageImportDialog.files = images;
      imageImportDialog.open = true;
      return true;
    }
    return false;
  }

  const typing = (target: EventTarget | null) =>
    target instanceof HTMLElement &&
    (target.isContentEditable || !!target.closest('input, textarea, select, [contenteditable]'));

  const carriesFiles = (e: DragEvent) => !!e.dataTransfer?.types.includes('Files');

  function paste(e: ClipboardEvent) {
    if (e.defaultPrevented || typing(e.target) || !e.clipboardData) return;
    if (open(Array.from(e.clipboardData.files))) e.preventDefault();
  }

  function dragover(e: DragEvent) {
    if (canRead && carriesFiles(e)) e.preventDefault(); // allows the drop
  }

  function drop(e: DragEvent) {
    // A dropzone in an open dialog has taken the files already.
    if (e.defaultPrevented || !canRead || !carriesFiles(e)) return;
    e.preventDefault(); // never let the browser open the file instead of Stovie
    open(Array.from(e.dataTransfer?.files ?? []));
  }
</script>

<svelte:window onpaste={paste} ondragover={dragover} ondrop={drop} />
