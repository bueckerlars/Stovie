import { fireEvent, render } from '@testing-library/svelte';
import { describe, expect, it, vi } from 'vitest';
import ImageCropper from './image-cropper.svelte';

const load = async (width: number, height: number) => {
  const onunreadable = vi.fn();
  const { container } = render(ImageCropper, { src: 'blob:picture', onunreadable });
  const picture = container.querySelector('img')!;
  Object.defineProperties(picture, {
    naturalWidth: { value: width },
    naturalHeight: { value: height }
  });
  await fireEvent.load(picture);
  return { picture, view: container.querySelector('[role=application]')!, onunreadable };
};

describe('ImageCropper', () => {
  it('adds up the small steps of a slow trackpad', async () => {
    const { picture, view } = await load(500, 500);
    for (let i = 0; i < 50; i++) await fireEvent.wheel(view, { deltaY: -2 });
    expect(parseFloat(picture.style.width)).toBeCloseTo(120, 0);
  });

  it('reports a picture without a size', async () => {
    const { onunreadable } = await load(0, 0);
    expect(onunreadable).toHaveBeenCalled();
  });
});
