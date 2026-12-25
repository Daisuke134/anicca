// The marketing site (aniccaai.com home, ManagerBench, blog): monochrome, blue for actions, no green.
import {defineTheme} from '@astryxdesign/core/theme';
import {aniccaTheme} from './anicca.mjs';

const systemSans =
  'BlinkMacSystemFont, "SF Pro Display", Inter, "Hiragino Sans", "Noto Sans JP", system-ui, sans-serif';

export const aniccaWebTheme = defineTheme({
  name: 'anicca-web',
  extends: aniccaTheme,
  typography: {
    body: {family: '-apple-system', fallbacks: systemSans},
    heading: {family: '-apple-system', fallbacks: systemSans},
  },
  tokens: {
    '--color-background-body': ['#FCFCFC', '#111112'],
    '--color-background-surface': ['#FFFFFF', '#1A1A1D'],
    '--color-background-card': ['#F5F5F7', '#1A1A1D'],
    '--color-background-popover': ['#FFFFFF', '#1A1A1D'],
    '--color-background-muted': ['#F3F2ED', '#1A1A1D'],
    '--color-background-inverted': ['#111112', '#FCFCFC'],
    '--color-text-primary': ['#111112', '#FCFCFC'],
    '--color-text-secondary': ['#444950', '#A8ADB5'],
    '--color-text-accent': ['#0064D4', '#4B93FF'],
    '--color-icon-primary': ['#111112', '#FCFCFC'],
    '--color-icon-secondary': ['#5D6C7B', '#A8ADB5'],
    '--color-icon-accent': ['#0064D4', '#4B93FF'],
    '--color-accent': ['#0064D4', '#4B93FF'],
    '--color-on-accent': ['#FFFFFF', '#111112'],
    '--color-accent-muted': ['#E5F0FC', '#1B2B42'],
    '--color-border-control': ['#80868E', '#7C828A'],
    '--focus-outline-color': ['#0064D4', '#4B93FF'],
  },
  localTokens: {
    '--anicca-color-accent-edge': 'transparent',
    '--anicca-color-selected-border': ['#0064D4', '#4B93FF'],
    '--anicca-color-heading': ['#111112', '#FCFCFC'],
  },
  components: {
    button: {base: {borderRadius: '9999px'}},
  },
});
