import Ionicons from '@expo/vector-icons/Ionicons';
import * as Location from 'expo-location';
import { useRouter } from 'expo-router';
import { useCallback, useEffect, useState } from 'react';
import {
  ActivityIndicator,
  Linking,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { BrandMark } from '@/components/BrandMark';
import { LevelBadge } from '@/components/LevelBadge';
import { formatDistance, formatKmRange } from '@/lib/format';
import { useScreenStatusBar } from '@/lib/status-bar';
import { useData } from '@/store/data';
import { useTheme } from '@/theme';
import type { GeoPoint, NearbyHotspot } from '@/types/hotspots';

type PermissionState = 'checking' | 'undetermined' | 'granted' | 'denied';

function RiskCard({ item, onPress }: { item: NearbyHotspot; onPress: () => void }) {
  const { colors, levelColor } = useTheme();
  const { hotspot, distanceM } = item;
  return (
    <Pressable
      onPress={onPress}
      style={({ pressed }) => [
        styles.nearCard,
        { backgroundColor: colors.surface, opacity: pressed ? 0.9 : 1 },
      ]}
      accessibilityRole="button"
      accessibilityLabel={`BR-${hotspot.br}, ${hotspot.municipio}, nível ${hotspot.level}`}
    >
      <Text style={[styles.distance, { color: colors.text }]}>{formatDistance(distanceM)}</Text>
      <View style={styles.nearBody}>
        <View style={styles.nearTitleRow}>
          <View style={[styles.riskDot, { backgroundColor: levelColor(hotspot.level) }]} />
          <Text style={[styles.nearTitle, { color: colors.text }]} numberOfLines={1}>
            BR-{hotspot.br} · {hotspot.municipio || hotspot.uf}
          </Text>
        </View>
        <Text style={[styles.nearSubtitle, { color: colors.textMuted }]} numberOfLines={1}>
          {formatKmRange(hotspot)} · {hotspot.n_acidentes} acidentes
        </Text>
        <LevelBadge level={hotspot.level} small />
      </View>
      <View style={[styles.smallScore, { backgroundColor: colors.primary }]}>
        <Text style={styles.smallScoreText}>{hotspot.score}</Text>
      </View>
    </Pressable>
  );
}

export default function NearbyScreen() {
  const { colors } = useTheme();
  const insets = useSafeAreaInsets();
  useScreenStatusBar('light');
  const { index, ready } = useData();
  const router = useRouter();

  const [permission, setPermission] = useState<PermissionState>('checking');
  const [gpsEnabled, setGpsEnabled] = useState(true);
  const [position, setPosition] = useState<GeoPoint | null>(null);
  const [nearby, setNearby] = useState<NearbyHotspot[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadPosition = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const servicesEnabled = await Location.hasServicesEnabledAsync();
      setGpsEnabled(servicesEnabled);
      if (!servicesEnabled) {
        setError('O GPS está desligado. Ative a localização do aparelho.');
        return;
      }
      const current = await Location.getCurrentPositionAsync({
        accuracy: Location.Accuracy.Balanced,
      });
      const point = {
        latitude: current.coords.latitude,
        longitude: current.coords.longitude,
      };
      setPosition(point);
      setNearby(index.nearestHotspots(point, 20));
    } catch {
      setError('Não foi possível obter sua posição agora.');
    } finally {
      setLoading(false);
    }
  }, [index]);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      const current = await Location.getForegroundPermissionsAsync().catch(() => null);
      if (cancelled) return;
      if (current?.granted) {
        setPermission('granted');
        await loadPosition();
      } else if (current?.status === 'denied') {
        setPermission('denied');
      } else {
        setPermission('undetermined');
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [loadPosition]);

  const requestPermission = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const requested = await Location.requestForegroundPermissionsAsync();
      if (requested.granted) {
        setPermission('granted');
        await loadPosition();
      } else {
        setPermission('denied');
      }
    } catch {
      setPermission('denied');
    } finally {
      setLoading(false);
    }
  }, [loadPosition]);

  if (!ready || permission === 'checking') {
    return (
      <View style={[styles.centered, { backgroundColor: colors.background }]}>
        <BrandMark size={48} color={colors.primary} />
        <ActivityIndicator size="large" color={colors.primary} />
      </View>
    );
  }

  const locationLabel = position
    ? `Localização ativa · ${nearby[0]?.hotspot.municipio || 'sua região'}`
    : gpsEnabled
      ? 'Buscando sua localização…'
      : 'GPS desligado';

  return (
    <View style={[styles.container, { backgroundColor: colors.background }]}>
      <View
        style={[
          styles.header,
          { backgroundColor: colors.primary, paddingTop: Math.max(insets.top, 20) + 8 },
        ]}
      >
        <View style={styles.logoBox}>
          <BrandMark size={24} color="#FFFFFF" />
        </View>
        <View style={styles.headerText}>
          <Text style={styles.eyebrow}>Perto de mim</Text>
          <Text style={styles.headerTitle}>Ao redor da sua rota</Text>
          <View style={styles.locationRow}>
            <View style={styles.locationDot} />
            <Text style={styles.locationText} numberOfLines={1}>
              {locationLabel}
            </Text>
          </View>
        </View>
      </View>

      <ScrollView
        contentContainerStyle={styles.content}
        showsVerticalScrollIndicator={false}
      >
        {permission !== 'granted' ? (
          <View style={[styles.emptyCard, { backgroundColor: colors.surface }]}>
            <View style={[styles.emptyIcon, { backgroundColor: colors.surfaceSoft }]}>
              <Ionicons name="location-outline" size={34} color={colors.primary} />
            </View>
            <Text style={[styles.emptyTitle, { color: colors.text }]}>Ative sua localização</Text>
            <Text style={[styles.emptyText, { color: colors.textMuted }]}>
              Precisamos dela para ordenar os trechos de risco mais próximos. A posição é usada
              apenas no aparelho.
            </Text>
            {permission === 'denied' ? (
              <Text style={[styles.warning, { color: colors.warning }]}>
                Permissão negada. Você pode liberar o acesso nas configurações do sistema.
              </Text>
            ) : null}
            <Pressable
              onPress={requestPermission}
              disabled={loading}
              style={[styles.primaryButton, { backgroundColor: colors.primary, opacity: loading ? 0.6 : 1 }]}
              accessibilityRole="button"
            >
              {loading ? (
                <ActivityIndicator color={colors.primaryText} />
              ) : (
                <Text style={[styles.primaryButtonText, { color: colors.primaryText }]}>
                  {permission === 'denied' ? 'Tentar novamente' : 'Permitir localização'}
                </Text>
              )}
            </Pressable>
            <Pressable
              onPress={() => Linking.openSettings()}
              style={[styles.secondaryButton, { borderColor: colors.border }]}
              accessibilityRole="button"
            >
              <Text style={[styles.secondaryButtonText, { color: colors.text }]}>
                Abrir ajustes do sistema
              </Text>
            </Pressable>
          </View>
        ) : (
          <>
            <View style={styles.sectionLabel}>
              <Text style={[styles.sectionTitle, { color: colors.text }]}>Mais próximos</Text>
              <Text style={[styles.sectionHint, { color: colors.textMuted }]}>por distância</Text>
            </View>

            {!gpsEnabled ? (
              <Text style={[styles.warning, { color: colors.warning }]}>
                GPS desligado. Ative a localização para calcular as distâncias.
              </Text>
            ) : null}
            {error ? (
              <Text style={[styles.warning, { color: colors.warning }]}>{error}</Text>
            ) : null}

            {loading && nearby.length === 0 ? (
              <ActivityIndicator style={styles.loader} color={colors.primary} />
            ) : nearby.length === 0 ? (
              <View style={[styles.emptyCard, { backgroundColor: colors.surface }]}>
                <View style={[styles.emptyIcon, { backgroundColor: colors.surfaceSoft }]}>
                  <Ionicons name="navigate-outline" size={34} color={colors.primary} />
                </View>
                <Text style={[styles.emptyTitle, { color: colors.text }]}>Nada por perto agora</Text>
                <Text style={[styles.emptyText, { color: colors.textMuted }]}>
                  {position
                    ? 'Não encontramos trechos de risco na área consultada.'
                    : 'Aguardando sua posição para calcular os trechos mais próximos.'}
                </Text>
                <Pressable
                  onPress={loadPosition}
                  style={[styles.primaryButton, { backgroundColor: colors.primary }]}
                  accessibilityRole="button"
                >
                  <Text style={[styles.primaryButtonText, { color: colors.primaryText }]}>
                    Atualizar posição
                  </Text>
                </Pressable>
              </View>
            ) : (
              nearby.map((item) => (
                <RiskCard
                  key={item.hotspot.id}
                  item={item}
                  onPress={() => router.push(`/hotspot/${item.hotspot.id}`)}
                />
              ))
            )}

            <View style={styles.headerActions}>
              <Pressable
                onPress={loadPosition}
                disabled={loading}
                style={[styles.primaryButtonSmall, { backgroundColor: colors.primary, opacity: loading ? 0.6 : 1 }]}
                accessibilityRole="button"
              >
                <Text style={[styles.primaryButtonText, { color: colors.primaryText }]}>
                  {loading ? 'Atualizando…' : 'Atualizar posição'}
                </Text>
              </Pressable>
              <Pressable
                onPress={() => Linking.openSettings()}
                style={[styles.secondaryButtonSmall, { borderColor: colors.border }]}
                accessibilityRole="button"
              >
                <Text style={[styles.secondaryButtonText, { color: colors.text }]}>Ajustes</Text>
              </Pressable>
            </View>
          </>
        )}
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
  },
  centered: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    gap: 14,
  },
  header: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    gap: 14,
    paddingHorizontal: 20,
    paddingBottom: 26,
    borderBottomLeftRadius: 28,
    borderBottomRightRadius: 28,
  },
  logoBox: {
    width: 44,
    height: 44,
    borderRadius: 15,
    backgroundColor: 'rgba(255,255,255,0.13)',
    alignItems: 'center',
    justifyContent: 'center',
  },
  headerText: {
    flex: 1,
  },
  eyebrow: {
    color: '#FFFFFF',
    fontSize: 10,
    fontWeight: '800',
    textTransform: 'uppercase',
    letterSpacing: 0.8,
  },
  headerTitle: {
    marginTop: 3,
    marginBottom: 8,
    color: '#FFFFFF',
    fontSize: 22,
    fontWeight: '800',
    letterSpacing: -0.6,
  },
  locationRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
  },
  locationDot: {
    width: 7,
    height: 7,
    borderRadius: 4,
    backgroundColor: '#FFFFFF',
  },
  locationText: {
    flex: 1,
    color: 'rgba(255,255,255,0.72)',
    fontSize: 10,
  },
  content: {
    padding: 14,
    gap: 10,
    paddingBottom: 28,
  },
  sectionLabel: {
    flexDirection: 'row',
    alignItems: 'baseline',
    justifyContent: 'space-between',
    marginTop: 4,
    marginHorizontal: 4,
    marginBottom: 1,
  },
  sectionTitle: {
    fontSize: 12,
    fontWeight: '800',
  },
  sectionHint: {
    fontSize: 9,
  },
  nearCard: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 12,
    padding: 14,
    borderRadius: 19,
  },
  distance: {
    width: 68,
    fontSize: 19,
    fontWeight: '800',
    letterSpacing: -1,
  },
  nearBody: {
    flex: 1,
    gap: 5,
    minWidth: 0,
  },
  nearTitleRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
  },
  riskDot: {
    width: 6,
    height: 6,
    borderRadius: 3,
  },
  nearTitle: {
    flex: 1,
    fontSize: 12,
    fontWeight: '800',
  },
  nearSubtitle: {
    fontSize: 9,
  },
  smallScore: {
    width: 38,
    height: 38,
    borderRadius: 12,
    alignItems: 'center',
    justifyContent: 'center',
  },
  smallScoreText: {
    color: '#FFFFFF',
    fontSize: 14,
    fontWeight: '800',
  },
  emptyCard: {
    alignItems: 'center',
    padding: 32,
    borderRadius: 22,
    marginTop: 18,
  },
  emptyIcon: {
    width: 64,
    height: 64,
    borderRadius: 20,
    alignItems: 'center',
    justifyContent: 'center',
  },
  emptyTitle: {
    marginTop: 18,
    marginBottom: 7,
    fontSize: 18,
    fontWeight: '800',
  },
  emptyText: {
    marginBottom: 18,
    fontSize: 12,
    lineHeight: 18,
    textAlign: 'center',
  },
  warning: {
    fontSize: 12,
    fontWeight: '600',
    lineHeight: 17,
  },
  loader: {
    marginVertical: 24,
  },
  primaryButton: {
    width: '100%',
    minHeight: 50,
    borderRadius: 16,
    alignItems: 'center',
    justifyContent: 'center',
  },
  primaryButtonText: {
    fontSize: 12,
    fontWeight: '800',
  },
  secondaryButton: {
    width: '100%',
    minHeight: 48,
    marginTop: 9,
    borderRadius: 16,
    borderWidth: 1.5,
    alignItems: 'center',
    justifyContent: 'center',
  },
  secondaryButtonText: {
    fontSize: 12,
    fontWeight: '700',
  },
  primaryButtonSmall: {
    flex: 1,
    minHeight: 46,
    borderRadius: 15,
    alignItems: 'center',
    justifyContent: 'center',
    paddingHorizontal: 14,
  },
  secondaryButtonSmall: {
    minHeight: 46,
    borderRadius: 15,
    borderWidth: 1.5,
    alignItems: 'center',
    justifyContent: 'center',
    paddingHorizontal: 16,
  },
  headerActions: {
    flexDirection: 'row',
    gap: 9,
    marginTop: 16,
  },
});
