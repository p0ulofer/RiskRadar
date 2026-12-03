import { StyleSheet, Text, View } from 'react-native';

import { levelLabel } from '@/lib/format';
import { useTheme } from '@/theme';
import type { Level } from '@/types/hotspots';

export function LevelBadge({ level, small = false }: { level: Level; small?: boolean }) {
  const { levelColor, levelTextColor } = useTheme();
  return (
    <View
      style={[
        styles.badge,
        small && styles.small,
        { backgroundColor: levelColor(level) },
      ]}
      accessibilityLabel={`Nível ${levelLabel(level)}`}
    >
      <Text
        style={[
          styles.text,
          small && styles.smallText,
          { color: levelTextColor(level) },
        ]}
      >
        {levelLabel(level).toUpperCase()}
      </Text>
    </View>
  );
}

const styles = StyleSheet.create({
  badge: {
    height: 24,
    borderRadius: 8,
    paddingHorizontal: 9,
    alignSelf: 'flex-start',
    alignItems: 'center',
    justifyContent: 'center',
  },
  small: {
    height: 20,
    paddingHorizontal: 7,
    borderRadius: 7,
  },
  text: {
    fontSize: 10,
    fontWeight: '800',
    letterSpacing: 0.5,
  },
  smallText: {
    fontSize: 8,
    letterSpacing: 0.4,
  },
});
