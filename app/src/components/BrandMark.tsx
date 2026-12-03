import { StyleSheet, View } from 'react-native';

/**
 * Marca do RiskRadar: um radar estilizado feito com Views, para funcionar
 * em qualquer plataforma sem depender de imagens.
 */
export function BrandMark({
  size = 32,
  color = '#FFFFFF',
}: {
  size?: number;
  color?: string;
}) {
  const inner = size * 0.62;
  const core = size * 0.3;
  const dot = Math.max(3, Math.round(size * 0.1));

  return (
    <View
      style={[
        styles.outer,
        {
          width: size,
          height: size,
          borderRadius: size / 2,
          borderColor: color,
          borderWidth: Math.max(1.5, size * 0.06),
        },
      ]}
    >
      <View
        style={{
          position: 'absolute',
          width: inner,
          height: inner,
          borderRadius: inner / 2,
          borderColor: color,
          borderWidth: Math.max(1, size * 0.045),
        }}
      />
      <View
        style={{
          position: 'absolute',
          width: core,
          height: core,
          borderRadius: core / 2,
          borderColor: color,
          borderWidth: Math.max(1, size * 0.04),
        }}
      />
      <View
        style={{
          width: dot,
          height: dot,
          borderRadius: dot / 2,
          backgroundColor: color,
        }}
      />
      <View
        style={[
          styles.sweep,
          {
            height: size * 0.4,
            width: Math.max(1, size * 0.035),
            backgroundColor: color,
          },
        ]}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  outer: {
    alignItems: 'center',
    justifyContent: 'center',
  },
  sweep: {
    position: 'absolute',
    left: '50%',
    bottom: '50%',
    marginLeft: -1,
    transform: [{ rotate: '42deg' }],
    transformOrigin: 'bottom',
  },
});
