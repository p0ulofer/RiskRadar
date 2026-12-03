import Ionicons from '@expo/vector-icons/Ionicons';
import { StyleSheet, Text, View } from 'react-native';

import { useTheme } from '@/theme';

export function DemoBanner() {
  const { colors } = useTheme();
  return (
    <View style={[styles.banner, { backgroundColor: colors.text }]}>
      <Ionicons name="information-circle-outline" size={16} color={colors.background} />
      <Text style={[styles.text, { color: colors.background }]}>
        Dados de demonstração — gerados sinteticamente
      </Text>
    </View>
  );
}

const styles = StyleSheet.create({
  banner: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 7,
    paddingVertical: 8,
    paddingHorizontal: 12,
  },
  text: {
    fontSize: 11,
    fontWeight: '700',
  },
});
