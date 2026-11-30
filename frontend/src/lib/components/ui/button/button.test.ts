import { render, screen } from '@testing-library/svelte';
import userEvent from '@testing-library/user-event';
import { createRawSnippet } from 'svelte';
import { describe, expect, it, vi } from 'vitest';
import { expectNoA11yViolations } from '../../../../test-utils/a11y';
import Button from './button.svelte';

const label = (text: string) => createRawSnippet(() => ({ render: () => `<span>${text}</span>` }));

describe('Button', () => {
  it('calls onclick and has no a11y violations', async () => {
    const onclick = vi.fn();
    const { container } = render(Button, { children: label('Speichern'), onclick });
    await userEvent.click(screen.getByRole('button', { name: 'Speichern' }));
    expect(onclick).toHaveBeenCalledOnce();
    await expectNoA11yViolations(container);
  });

  it('does not fire when disabled', async () => {
    const onclick = vi.fn();
    render(Button, { children: label('Löschen'), onclick, disabled: true });
    await userEvent.click(screen.getByRole('button', { name: 'Löschen' }));
    expect(onclick).not.toHaveBeenCalled();
  });

  it('renders a link when href is set', () => {
    render(Button, { children: label('Neues Rezept'), href: '/recipes/new' });
    expect(screen.getByRole('link', { name: 'Neues Rezept' })).toHaveAttribute(
      'href',
      '/recipes/new'
    );
  });
});
