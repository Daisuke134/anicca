// Anicca's look, written as an Astryx theme. This is the only place where a brand value is typed.
// Every other file (CSS, JSON, Swift) is generated from here by build.mjs.
import {defineTheme} from '@astryxdesign/core/theme';
import {neutralTheme} from '@astryxdesign/theme-neutral/built';

// Anicca is a Buddhist company, and the look says so: cream paper, the deep green of a forest
// monastery, and the ochre robe of the forest monks for the one thing to press.
// The bright green belongs to the app icon only.
// Raw brand colors. Screens never use these names; they use the roles below.
const brand = {
  cream: '#FEF9F1',
  ink: '#1F212B',
  inkMuted: '#606370',
  forest: '#1B3B2B',
  robe: '#E6A23C',
  robeEdge: '#B0681A',
  robeText: '#8A4F12',
  robeNight: '#F0BC6B',
};

export const aniccaHeading = {
  family: 'Georgia',
  fallbacks: '"Hiragino Mincho ProN", "Noto Serif JP", "Times New Roman", serif',
};

export const aniccaTheme = defineTheme({
  name: 'anicca',
  extends: neutralTheme,
  typography: {
    scale: {base: 16, ratio: 1.25},
    body: {
      family: 'Inter',
      fallbacks:
        '-apple-system, BlinkMacSystemFont, "Hiragino Sans", "Noto Sans JP", "Segoe UI", sans-serif',
    },
    heading: aniccaHeading,
  },
  tokens: {
    // Surfaces: warm cream page, white cards.
    '--color-background-body': [brand.cream, '#121A15'],
    '--color-background-surface': ['#FFFFFF', '#1A241D'],
    '--color-background-card': ['#FFFFFF', '#1F2A22'],
    '--color-background-popover': ['#FFFFFF', '#1F2A22'],
    '--color-background-muted': ['#F6F0E5', '#1A241D'],
    '--color-background-inverted': [brand.forest, '#F1F4EC'],

    // Text. Muted text is darker than the old #8C8F99, which was 3.1:1 on cream.
    '--color-text-primary': [brand.ink, '#F1F4EC'],
    '--color-text-secondary': [brand.inkMuted, '#A9B0A6'],
    '--color-text-accent': [brand.robeText, brand.robeNight],
    '--color-icon-primary': [brand.ink, '#F1F4EC'],
    '--color-icon-secondary': [brand.inkMuted, '#A9B0A6'],
    '--color-icon-accent': [brand.robeText, brand.robeNight],

    // The one primary action. Ink on the robe color is 7.3:1; white on it is 2.2:1.
    '--color-accent': brand.robe,
    '--color-on-accent': brand.ink,
    '--color-accent-muted': ['#FBE9CB', '#44321A'],

    // Lines that people need to see to use a control keep 3:1.
    '--color-border': ['#1F212B1F', '#FFFFFF1F'],
    '--color-border-emphasized': ['#1F212B33', '#FFFFFF33'],
    '--color-border-control': ['#858075', '#7E8A80'],
    '--focus-outline-color': [brand.robeEdge, brand.robeNight],

    '--shadow-inset-hover': 'inset 0px 0px 0px 2px #B0681A4D',
    '--shadow-inset-selected': 'inset 0px 0px 0px 2px #B0681A80',

    '--radius-inner': '8px',
    '--radius-element': '12px',
    '--radius-container': '16px',
  },
  localTokens: {
    // The 3pt lower edge that makes the main button feel pressable, and the selected outline.
    '--anicca-color-accent-edge': brand.robeEdge,
    '--anicca-color-selected-border': [brand.robeEdge, brand.robeNight],
    '--anicca-color-heading': [brand.forest, '#F1F4EC'],
    // Fingers need 44pt. Astryx's 28/32/36px control heights are for a mouse.
    '--anicca-size-touch': '44px',
  },
  components: {
    button: {
      'variant:primary': {boxShadow: '0 3px 0 var(--anicca-color-accent-edge)'},
    },
    heading: {
      base: {color: 'var(--anicca-color-heading)'},
    },
  },
});
