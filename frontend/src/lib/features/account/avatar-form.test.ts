import { fireEvent, render, screen } from '@testing-library/svelte';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { expectNoA11yViolations } from '../../../test-utils/a11y';
import { api, type User } from '$lib/api';
import { session } from '../session.svelte';
import AvatarForm from './avatar-form.svelte';

const user = (avatar_url: string | null) => ({ display_name: 'Anna', avatar_url }) as User;

beforeEach(() => {
  window.matchMedia ??= ((q: string) => ({
    matches: true,
    media: q,
    addEventListener() {},
    removeEventListener() {}
  })) as never;
  URL.createObjectURL = () => 'blob:picture';
  URL.revokeObjectURL = () => {};
});

describe('AvatarForm', () => {
  it('crops a picked picture before uploading it', async () => {
    session.user = user(null);
    const set = vi.spyOn(api.me, 'setAvatar').mockResolvedValue(user('/a?v=1'));
    const drawImage = vi.fn();
    vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue({
      fillRect() {},
      drawImage
    } as never);
    HTMLCanvasElement.prototype.toBlob = function (done) {
      done(new Blob(['x']));
    };
    render(AvatarForm);

    const file = new File(['x'], 'ich.png', { type: 'image/png' });
    await userEvent.click(screen.getByRole('button', { name: 'Bild ändern' }));
    expect(screen.getByLabelText('Bild hierher ziehen oder klicken')).toBeTruthy();
    expect(screen.getByRole('button', { name: 'Bild hochladen' })).toBeTruthy();
    await expectNoA11yViolations(document.body);
    await userEvent.upload(screen.getByLabelText('Bilddatei'), file);
    const picture = document.body.querySelector('img[src="blob:picture"]')!;
    Object.defineProperties(picture, {
      naturalWidth: { value: 900 },
      naturalHeight: { value: 500 }
    });
    await fireEvent.load(picture);
    await expectNoA11yViolations(document.body);
    expect(set).not.toHaveBeenCalled();

    await userEvent.click(screen.getByRole('button', { name: 'Speichern' }));
    expect(drawImage.mock.calls[0].slice(1)).toEqual([200, 0, 500, 500, 0, 0, 500, 500]);
    expect(set).toHaveBeenCalled();
  });

  it('asks for another picture if one cannot be opened', async () => {
    session.user = user(null);
    render(AvatarForm);
    await userEvent.click(screen.getByRole('button', { name: 'Bild ändern' }));
    await userEvent.upload(
      screen.getByLabelText('Bilddatei'),
      new File(['x'], 'a.png', { type: 'image/png' })
    );
    await fireEvent.error(document.body.querySelector('img[src="blob:picture"]')!);
    expect(screen.getByText(/lässt sich nicht öffnen/)).toBeTruthy();
    expect(screen.getByRole('button', { name: 'Bild hochladen' })).toBeTruthy();
  });

  it('shows the initial if the picture is gone', async () => {
    session.user = user('/gone');
    const { container } = render(AvatarForm);
    await fireEvent.error(container.querySelector('img')!);
    expect(container.querySelector('img')).toBeNull();
  });

  it('removes the picture', async () => {
    session.user = user('/a?v=1');
    const remove = vi.spyOn(api.me, 'deleteAvatar').mockResolvedValue(user(null));
    render(AvatarForm);
    await userEvent.click(screen.getByRole('button', { name: 'Entfernen' }));
    expect(remove).toHaveBeenCalled();
    expect(screen.queryByRole('button', { name: 'Entfernen' })).toBeNull();
  });
});
