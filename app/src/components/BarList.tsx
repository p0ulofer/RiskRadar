import { StyleSheet, Text, View } from 'react-native';

import { useTheme } from '@/theme';

interface BarItem {
  label: string;
  value: number;
}

interface Props {
  title: string;
  items: BarItem[];
  color?: string;
  emptyLabel?: string;
}

export function BarList({ title, items, color, emptyLabel = 'Sem dados' }: Props) {
  const { colors } = useTheme();
  const max = Math.max(1, ...items.map((item) => item.value));
  return (
    <View style={styles.container}>
      <Text style={[styles.title, { color: colors.text }]}>{title}</Text>
      {items.length === 0 ? (
        <Text style={[styles.empty, { color: colors.textMuted }]}>{emptyLabel}</Text>
      ) : (
        items.map((item) => (
          <View key={item.label} style={styles.row}>
            <View style={styles.labelRow}>
              <Text style={[styles.label, { color: colors.text }]} numberOfLines={2}>
                {item.label}
              </Text>
              <Text style={[styles.value, { color: colors.text }]}>{item.value}</Text>
            </View>
            <View style={[styles.track, { backgroundColor: colors.surfaceAlt }]}>
              <View
                style={[
                  styles.fill,
                  {
                    backgroundColor: color ?? colors.primary,
                    width: `${Math.max(4, (item.value / max) * 100)}%`,
                  },
                ]}
              />
            </View>
          </View>
        ))
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    gap: 12,
  },
  title: {
    fontSize: 15,
    fontWeight: '700',
    letterSpacing: -0.3,
    marginBottom: 1,
  },
  row: {
    gap: 7,
  },
  labelRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    gap: 10,
  },
  label: {
    flex: 1,
    fontSize: 11,
  },
  value: {
    fontSize: 10,
    fontWeight: '800',
  },
  track: {
    height: 7,
    borderRadius: 6,
    overflow: 'hidden',
  },
  fill: {
    height: 7,
    borderRadius: 6,
  },
  empty: {
    fontSize: 12,
  },
});
