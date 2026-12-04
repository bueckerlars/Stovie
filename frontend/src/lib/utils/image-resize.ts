/** Long edge limit for uploads (spec 5.4): phone photos shrink to a few hundred KB. */
export const MAX_EDGE = 2048;

/**
 * Returns the file itself when it is small enough (or cannot be decoded, e.g. HEIC: the server answers
 * with a clear error), otherwise a JPEG with the long edge scaled to `maxEdge`.
 */
export async function downscale(file: File, maxEdge = MAX_EDGE): Promise<Blob> {
  let bitmap: ImageBitmap;
  try {
    bitmap = await createImageBitmap(file, { imageOrientation: 'from-image' });
  } catch {
    return file;
  }
  const longEdge = Math.max(bitmap.width, bitmap.height);
  if (longEdge <= maxEdge) {
    bitmap.close();
    return file;
  }
  const scale = maxEdge / longEdge;
  const canvas = document.createElement('canvas');
  canvas.width = Math.round(bitmap.width * scale);
  canvas.height = Math.round(bitmap.height * scale);
  const context = canvas.getContext('2d');
  if (!context) return file;
  context.fillStyle = '#fff'; // PNG transparency would turn black in JPEG
  context.fillRect(0, 0, canvas.width, canvas.height);
  context.drawImage(bitmap, 0, 0, canvas.width, canvas.height);
  bitmap.close();
  const blob = await new Promise<Blob | null>((resolve) =>
    canvas.toBlob(resolve, 'image/jpeg', 0.88)
  );
  return blob ?? file;
}
