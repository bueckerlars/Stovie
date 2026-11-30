import '../src/lib/styles/app.css';
import { withThemeByClassName } from '@storybook/addon-themes';
import type { Preview } from '@storybook/sveltekit';

const preview: Preview = {
  parameters: { layout: 'padded', viewport: { options: {} } },
  decorators: [
    // Same mechanism as mode-watcher in the app: class `dark` on <html>.
    withThemeByClassName({ themes: { light: '', dark: 'dark' }, defaultTheme: 'light' })
  ],
  initialGlobals: { viewport: { value: undefined } }
};

export default preview;
