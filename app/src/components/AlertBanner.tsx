import Ionicons from '@expo/vector-icons/Ionicons';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { useAlerts } from '@/store/alerts';
import { cardShadow, useTheme } from '@/theme';

export function AlertBanner() {
  const { activeAlert, dismissAlert } = useAlerts();
  const { levelColor } = useTheme();
  const insets = useSafeAreaInsets();

  if (!activeAlert) return null;

  const color = levelColor(activeAlert.hotspot.level);
  const darkText = activeAlert.hotspot.level === 'medio';
  const textColor = darkText ? '#071A4D' : '#FFFFFF';

  return (
    <View style={[styles.wrapper, { top: insets.top + 8 }]} pointerEvents="box-none">
      <View style={[styles.banner, { backgroundColor: color }, cardShadow]}>
        <View style={styles.iconBox}>
          <Ionicons name="warning-outline" size={24} color={color} />
        </View>
        <View style={styles.content}>
          <Text style={[styles.title, { color: textColor }]}>Trecho de risco à frente</Text>
          <Text style={[styles.message, { color: textColor }]}>{activeAlert.message}</Text>
        </View>
        <Pressable
          onPress={dismissAlert}
          style={[
            styles.close,
            { backgroundColor: darkText ? 'rgba(7,26,77,0.08)' : 'rgba(255,255,255,0.18)' },
          ]}
          accessibilityRole="button"
          accessibilityLabel="Fechar alerta"
        >
          <Ionicons name="close" size={20} color={textColor} />
        </Pressable>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  wrapper: {
    position: 'absolute',
    left: 12,
    right: 12,
    zIndex: 1000,
    elevation: 12,
  },
  banner: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 12,
    minHeight: 88,
    padding: 12,
    borderRadius: 22,
  },
  iconBox: {
    width: 48,
    height: 48,
    borderRadius: 15,
    backgroundColor: '#FFFFFF',
    alignItems: 'center',
    justifyContent: 'center',
  },
  content: {
    flex: 1,
    gap: 3,
  },
  title: {
    fontSize: 15,
    fontWeight: '800',
    lineHeight: 19,
  },
  message: {
    fontSize: 11,
    lineHeight: 15,
    opacity: 0.94,
  },
  close: {
    alignSelf: 'flex-start',
    width: 34,
    height: 34,
    borderRadius: 17,
    alignItems: 'center',
    justifyContent: 'center',
  },
});
