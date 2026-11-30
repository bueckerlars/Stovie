import js from '@eslint/js';
import boundaries from 'eslint-plugin-boundaries';
import svelte from 'eslint-plugin-svelte';
import globals from 'globals';
import ts from 'typescript-eslint';

const restrictedElements = [
  'button',
  'input',
  'select',
  'textarea',
  'dialog',
  'form',
  'a',
  'table',
  'img'
].map((element) => ({
  elements: [element],
  message: `Use the matching component from $lib/components/ui instead of a raw <${element}>.`
}));

export default ts.config(
  { ignores: ['build/', '.svelte-kit/', 'node_modules/', 'storybook-static/'] },
  js.configs.recommended,
  ...ts.configs.recommended,
  ...svelte.configs.recommended,
  {
    languageOptions: { globals: { ...globals.browser, ...globals.node } }
  },
  {
    files: ['**/*.svelte', '**/*.svelte.ts'],
    languageOptions: { parserOptions: { parser: ts.parser } }
  },
  {
    rules: { 'svelte/no-at-html-tags': 'error' }
  },
  // Pages and features: only components, no raw interactive elements, no free styling.
  {
    files: ['src/routes/**/*.svelte', 'src/lib/features/**/*.svelte'],
    rules: {
      'svelte/no-restricted-html-elements': ['error', ...restrictedElements],
      'svelte/no-inline-styles': 'error',
      'no-restricted-syntax': [
        'error',
        {
          selector: 'SvelteStyleElement',
          message:
            'No <style> blocks in routes or features. Build a component in lib/components instead.'
        }
      ]
    }
  },
  // Import boundaries: routes -> features -> patterns -> ui -> styles, never upward.
  {
    files: ['src/**/*.{ts,svelte}'],
    plugins: { boundaries },
    settings: {
      'import/resolver': { typescript: { project: './.svelte-kit/tsconfig.json' } },
      'boundaries/files': [{ pattern: 'src/lib/features/*.{ts,svelte}', category: 'feature-core' }],
      'boundaries/elements': [
        { type: 'routes', partialMatch: false, pattern: 'src/routes/**' },
        {
          type: 'feature',
          partialMatch: false,
          pattern: 'src/lib/features/*/**',
          capture: ['name']
        },
        { type: 'patterns', partialMatch: false, pattern: 'src/lib/components/patterns/**' },
        { type: 'ui', partialMatch: false, pattern: 'src/lib/components/ui/**' },
        { type: 'api', partialMatch: false, pattern: 'src/lib/api/**' },
        { type: 'styles', partialMatch: false, pattern: 'src/lib/styles/**' },
        { type: 'util', partialMatch: false, pattern: 'src/lib/utils/**' }
      ]
    },
    rules: {
      'boundaries/dependencies': [
        'error',
        {
          default: 'disallow',
          policies: [
            {
              from: { element: { type: 'routes' } },
              allow: {
                to: {
                  element: {
                    types: ['routes', 'feature', 'patterns', 'ui', 'api', 'util', 'styles']
                  }
                }
              }
            },
            // Feature framework files (registry.ts, index.ts, slot.svelte ...): only routes and features use them.
            {
              from: { element: { types: ['routes', 'feature'] } },
              allow: { to: { file: { categories: 'feature-core' } } }
            },
            {
              from: { file: { categories: 'feature-core' } },
              allow: { to: { element: { types: ['feature', 'ui', 'api'] } } }
            },
            {
              from: { file: { categories: 'feature-core' } },
              allow: { to: { file: { categories: 'feature-core' } } }
            },
            {
              from: { element: { type: 'feature' } },
              allow: {
                to: { element: { types: ['patterns', 'ui', 'api', 'util'] } }
              }
            },
            {
              from: { element: { type: 'feature' } },
              allow: {
                to: {
                  element: {
                    type: 'feature',
                    captured: { name: '{{ from.element.captured.name }}' }
                  }
                }
              }
            },
            {
              from: { element: { type: 'patterns' } },
              allow: { to: { element: { types: ['patterns', 'ui', 'util'] } } }
            },
            {
              from: { element: { type: 'ui' } },
              allow: { to: { element: { types: ['ui', 'util', 'styles'] } } }
            },
            { from: { element: { type: 'api' } }, allow: { to: { element: { type: 'api' } } } }
          ]
        }
      ]
    }
  },
  // Wrappers pass hrefs through, callers decide (internal or external).
  {
    files: ['src/lib/components/**/*.svelte'],
    rules: { 'svelte/no-navigation-without-resolve': 'off' }
  },
  // Lucide only through the Icon primitive.
  {
    files: ['src/**/*.{ts,svelte}'],
    ignores: ['src/lib/components/ui/icon/**'],
    rules: {
      'no-restricted-imports': [
        'error',
        {
          patterns: [
            { group: ['@lucide/svelte', '@lucide/svelte/*'], message: 'Use the Icon primitive.' }
          ]
        }
      ]
    }
  },
  {
    files: ['**/*.test.ts', 'src/test-setup.ts', '.storybook/**', 'src/**/*.stories.svelte'],
    rules: { 'boundaries/dependencies': 'off', 'no-restricted-syntax': 'off' }
  }
);
