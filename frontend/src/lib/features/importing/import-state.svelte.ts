/** Module wide so the menu item (inside the closing menu) can open the dialog rendered beside it. */
export const importDialog = $state({ open: false });
export const textImportDialog = $state({ open: false });
/** `files`: handed over by paste or drop (capture-listener), taken by the dialog when it opens. */
export const imageImportDialog = $state({ open: false, files: [] as File[] });
export const pdfImportDialog = $state({ open: false, files: [] as File[] });
export const generateDialog = $state({ open: false });
export const openImportsDialog = $state({ open: false });
