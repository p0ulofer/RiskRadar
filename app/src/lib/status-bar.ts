import { useFocusEffect } from 'expo-router';
import { setStatusBarStyle, type StatusBarStyle } from 'expo-status-bar';
import { useCallback } from 'react';

/**
 * Ajusta os ícones da barra de status enquanto a tela está em foco.
 * Os headers azuis usam "light"; o mapa usa "auto" para acompanhar o tema.
 */
export function useScreenStatusBar(style: StatusBarStyle) {
  useFocusEffect(
    useCallback(() => {
      setStatusBarStyle(style, true);
    }, [style])
  );
}
