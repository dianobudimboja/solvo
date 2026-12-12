/**
 * Tokens do design system Solvo (ver "Solvo — identidade visual").
 * Manter os nomes iguais aos do tokens.json.
 */
import { useColorScheme } from 'react-native';

const light = {
  surface: '#FFFFFF',
  surfaceAlt: '#F4F6FA',
  surfaceRaised: '#FFFFFF',
  line: '#DDE3EC',
  lineStrong: '#7D899B',
  ink: '#0B1B33',
  inkMuted: '#556175',
  navy: '#0B1B33',
  blue: '#2457F5',
  blueStrong: '#1A43C7',
  blueSoft: '#E8EEFF',
  onBlue: '#FFFFFF',
  mint: '#19C2A0',
  mintSoft: '#E3F8F3',
  success: '#0B7F69',
  warning: '#9A5B00',
  danger: '#C8342C',
};

const dark: typeof light = {
  surface: '#0A1222',
  surfaceAlt: '#111C30',
  surfaceRaised: '#15213A',
  line: '#24324C',
  lineStrong: '#5E6C84',
  ink: '#EEF2F8',
  inkMuted: '#9AA6BA',
  navy: '#22396E',
  blue: '#6A8DFF',
  blueStrong: '#8FA9FF',
  blueSoft: '#17264A',
  onBlue: '#0A1222',
  mint: '#19C2A0',
  mintSoft: '#0F3330',
  success: '#3DD6B5',
  warning: '#F0B54A',
  danger: '#FF7A70',
};

export type Colors = typeof light;

export const space = { 1: 4, 2: 8, 3: 12, 4: 16, 5: 24, 6: 32, 7: 48, 8: 64 } as const;
export const radius = { sm: 6, md: 10, lg: 14, full: 999 } as const;

export const font = {
  display: 'Manrope_800ExtraBold',
  heading: 'Manrope_700Bold',
  headingSemi: 'Manrope_600SemiBold',
  body: 'Inter_400Regular',
  medium: 'Inter_500Medium',
  semibold: 'Inter_600SemiBold',
} as const;

export const type = {
  display: { fontFamily: font.display, fontSize: 32, lineHeight: 38, letterSpacing: -0.6 },
  h1: { fontFamily: font.heading, fontSize: 24, lineHeight: 30, letterSpacing: -0.3 },
  h2: { fontFamily: font.heading, fontSize: 20, lineHeight: 26 },
  h3: { fontFamily: font.headingSemi, fontSize: 17, lineHeight: 22 },
  bodyLg: { fontFamily: font.body, fontSize: 17, lineHeight: 26 },
  body: { fontFamily: font.body, fontSize: 15, lineHeight: 22 },
  label: { fontFamily: font.medium, fontSize: 14, lineHeight: 20 },
  caption: { fontFamily: font.medium, fontSize: 12, lineHeight: 16 },
} as const;

/**
 * O Solvo usa sempre o tema claro (decisão de produto). Os tokens do tema
 * escuro ficam definidos para uma versão futura.
 */
export const FORCE_LIGHT = true;

export function useColors(): Colors {
  const scheme = useColorScheme();
  return !FORCE_LIGHT && scheme === 'dark' ? dark : light;
}
