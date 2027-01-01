import { render, screen } from '@testing-library/svelte';
import userEvent from '@testing-library/user-event';
import { userPrefersMode } from 'mode-watcher';
import { expect, it } from 'vitest';
import { expectNoA11yViolations } from '../../../test-utils/a11y';
import AppearanceSettings from './appearance-settings.svelte';

it('follows the system until the user picks a mode', async () => {
  const { container } = render(AppearanceSettings);
  expect(screen.getByRole('radio', { name: /System/ })).toBeChecked();
  await userEvent.click(screen.getByRole('radio', { name: /Dunkel/ }));
  expect(screen.getByRole('radio', { name: /Dunkel/ })).toBeChecked();
  expect(userPrefersMode.current).toBe('dark');
  await expectNoA11yViolations(container);
});
