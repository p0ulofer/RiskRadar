import { useMemo } from 'react';
import { useColorScheme } from 'react-native';

import type { Level } from '@/types/hotspots';

/**
 * Identidade visual do novo design (Figma):
 * azul institucional, navy para texto, fundo azul-acinzentado e
 * quatro níveis de risco bem contrastados.
 */
export const risk = {
  low: '#0E359D',
  medium: '#FFD60A',
  high: '#FF9A1F',
  critical: '#E5322D',
} as const;

export const levelColors: Record<Level, { light: string; dark: string }> = {
  baixo: { light: risk.low, dark: '#5B8CFF' },
  medio: { light: risk.medium, dark: '#FFE45C' },
  alto: { light: risk.high, dark: '#FFB45F' },
  critico: { light: risk.critical, dark: '#FF6B66' },
};

export const levelLabels: Record<Level, string> = {
  baixo: 'Baixo',
  medio: 'Médio',
  alto: 'Alto',
  critico: 'Crítico',
};

export const levelOrder: Level[] = ['baixo', 'medio', 'alto', 'critico'];

export const palette = {
  light: {
    background: '#F2F5FC',
    surface: '#FFFFFF',
    surfaceAlt: '#E5EAF4',
    surfaceSoft: '#EDF2FF',
    text: '#071A4D',
    textMuted: '#657394',
    border: '#E7EBF3',
    primary: '#0E359D',
    primaryText: '#FFFFFF',
    danger: '#E5322D',
    warning: '#FF9A1F',
    success: '#0E359D',
    mapOverlay: 'rgba(255,255,255,0.94)',
    overlayBorder: 'rgba(255,255,255,0.78)',
  },
  dark: {
    background: '#0A1024',
    surface: '#111A33',
    surfaceAlt: '#1B2542',
    surfaceSoft: '#16224A',
    text: '#EDF1FA',
    textMuted: '#94A3C4',
    border: '#263252',
    primary: '#3D6FE8',
    primaryText: '#FFFFFF',
    danger: '#FF6B66',
    warning: '#FFB45F',
    success: '#5B8CFF',
    mapOverlay: 'rgba(17,26,51,0.94)',
    overlayBorder: 'rgba(38,50,82,0.9)',
  },
};

export type AppColors = typeof palette.light;

export function useTheme() {
  const scheme = useColorScheme();
  const isDark = scheme === 'dark';
  return useMemo(() => {
    const colors = isDark ? palette.dark : palette.light;
    return {
      isDark,
      colors,
      levelColor: (level: Level) => levelColors[level][isDark ? 'dark' : 'light'],
      levelTextColor: (level: Level) =>
        level === 'medio' || isDark ? '#071A4D' : '#FFFFFF',
      spacing: (multiplier = 1) => 8 * multiplier,
    };
  }, [isDark]);
}

export const radius = {
  sm: 10,
  md: 14,
  lg: 20,
  xl: 25,
  pill: 999,
};

export const font = {
  tiny: 9,
  small: 11,
  body: 14,
  subtitle: 16,
  title: 20,
  hero: 26,
};

/** Sombra suave usada nos cards flutuantes do design. */
export const cardShadow = {
  shadowColor: '#071A4D',
  shadowOpacity: 0.12,
  shadowRadius: 20,
  shadowOffset: { width: 0, height: 8 },
  elevation: 6,
} as const;
