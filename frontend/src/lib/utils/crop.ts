/** The square cut out of a picture, in its own pixels: `side` long around the centre `x`/`y`. */
export type Crop = { x: number; y: number; side: number };

const within = (value: number, min: number, max: number) => Math.min(max, Math.max(min, value));

/** Keeps the square inside the picture. `zoom` 1 takes all of the shorter edge. */
export function clampCrop(width: number, height: number, zoom: number, x: number, y: number): Crop {
  const side = Math.min(width, height) / Math.max(1, zoom);
  return {
    side,
    x: within(x, side / 2, width - side / 2),
    y: within(y, side / 2, height - side / 2)
  };
}
