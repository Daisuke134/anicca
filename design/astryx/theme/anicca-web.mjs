// The website (aniccaai.com home, ManagerBench, blog): Anicca's colors, with the system font and pill buttons.
import {defineTheme} from '@astryxdesign/core/theme';
import {aniccaHeading, aniccaTheme} from './anicca.mjs';

const systemSans =
  'BlinkMacSystemFont, "SF Pro Display", Inter, "Hiragino Sans", "Noto Sans JP", system-ui, sans-serif';

export const aniccaWebTheme = defineTheme({
  name: 'anicca-web',
  extends: aniccaTheme,
  typography: {
    body: {family: '-apple-system', fallbacks: systemSans},
    heading: aniccaHeading,
  },
  localTokens: {
    '--anicca-color-accent-edge': 'transparent',
  },
  components: {
    button: {base: {borderRadius: '9999px'}},
  },
});
