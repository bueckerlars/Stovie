import axe from 'axe-core';
import { expect } from 'vitest';

/** Fails when axe finds WCAG A/AA violations. Colour contrast is skipped: jsdom has no layout/CSS. */
export async function expectNoA11yViolations(container: Element) {
  const results = await axe.run(container, {
    runOnly: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa'],
    rules: { 'color-contrast': { enabled: false } }
  });
  const summary = results.violations.map((v) => `${v.id}: ${v.help}`).join('\n');
  expect(summary).toBe('');
}
