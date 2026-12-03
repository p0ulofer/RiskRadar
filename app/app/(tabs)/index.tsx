import Ionicons from '@expo/vector-icons/Ionicons';
import * as Location from 'expo-location';
import { useLocalSearchParams, useRouter } from 'expo-router';
import { useEffect, useMemo, useState } from 'react';
import {
  ActivityIndicator,
  Pressable,
  StyleSheet,
  Text,
  View,
} from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { BrandMark } from '@/components/BrandMark';
import { DemoBanner } from '@/components/DemoBanner';
import { FilterModal } from '@/components/FilterModal';
import { LeafletMap } from '@/components/LeafletMap';
import { LevelBadge } from '@/components/LevelBadge';
import { formatKmRange, levelLabel } from '@/lib/format';
import { HotspotIndex, filterHotspots } from '@/lib/geo';
import { useScreenStatusBar } from '@/lib/status-bar';
import { useData } from '@/store/data';
import { useSettings } from '@/store/settings';
import { cardShadow, levelOrder, radius, useTheme } from '@/theme';
import type { GeoRegion, Hotspot } from '@/types/hotspots';

const NORTHEAST_REGION: GeoRegion = {
  latitude: -8.6,
  longitude: -37.6,
  latitudeDelta: 16,
  longitudeDelta: 16,
};

const MAX_MARKERS = 150;

export default function MapScreen() {
  const router = useRouter();
  const insets = useSafeAreaInsets();
  useScreenStatusBar('auto');
  const { colors, levelColor } = useTheme();
  const { document, ready } = useData();
  const { settings, updateFilters } = useSettings();
  const { hotspotId, focusAt } = useLocalSearchParams<{
    hotspotId?: string;
    focusAt?: string;
  }>();

  const [userRegion, setUserRegion] = useState<GeoRegion | null>(null);
  const [initialUserRegion, setInitialUserRegion] = useState<GeoRegion | null>(null);
  const [region, setRegion] = useState<GeoRegion>(NORTHEAST_REGION);
  const [selectedState, setSelectedState] = useState<Hotspot | null>(null);
  const [dismissedFocusToken, setDismissedFocusToken] = useState<string | null | undefined>(
    undefined
  );
  const [filterOpen, setFilterOpen] = useState(false);
  const [userFocusToken, setUserFocusToken] = useState(0);

  const focusToken = hotspotId ? `${hotspotId}:${focusAt ?? ''}` : null;

  const targetHotspot = useMemo(
    () =>
      ready && hotspotId
        ? document.hotspots.find((item) => item.id === hotspotId) ?? null
        : null,
    [ready, hotspotId, document.hotspots]
  );
  const targetRegion = useMemo<GeoRegion | null>(
    () =>
      targetHotspot
        ? {
            latitude: targetHotspot.lat,
            longitude: targetHotspot.lng,
            latitudeDelta: 0.05,
            longitudeDelta: 0.05,
          }
        : null,
    [targetHotspot]
  );
  const selected =
    targetHotspot && dismissedFocusToken !== focusToken ? targetHotspot : selectedState;

  useEffect(() => {
    let cancelled = false;
    let subscription: Location.LocationSubscription | null = null;
    (async () => {
      try {
        let permission = await Location.getForegroundPermissionsAsync();
        // Solicita a permissão se o usuário ainda não decidiu; respeita a
        // negativa explícita (canAskAgain === false).
        if (!permission.granted && permission.canAskAgain) {
          permission = await Location.requestForegroundPermissionsAsync();
        }
        if (!permission.granted || cancelled) return;
        const position = await Location.getCurrentPositionAsync({
          accuracy: Location.Accuracy.Balanced,
        });
        if (cancelled) return;
        const next: GeoRegion = {
          latitude: position.coords.latitude,
          longitude: position.coords.longitude,
          latitudeDelta: 0.15,
          longitudeDelta: 0.15,
        };
        setUserRegion(next);
        // Foco inicial da câmera: só é usado uma vez para não prender o mapa.
        setInitialUserRegion(next);
        setRegion(next);
        // Acompanha o deslocamento para manter o ícone atualizado em tempo real.
        subscription = await Location.watchPositionAsync(
          {
            accuracy: Location.Accuracy.Balanced,
            distanceInterval: 25,
            timeInterval: 10_000,
          },
          (update) => {
            if (cancelled) return;
            setUserRegion({
              latitude: update.coords.latitude,
              longitude: update.coords.longitude,
              latitudeDelta: 0.15,
              longitudeDelta: 0.15,
            });
          }
        );
      } catch {
        // Mantém o mapa centrado no Nordeste.
      }
    })();
    return () => {
      cancelled = true;
      subscription?.remove();
    };
  }, []);

  const filtered = useMemo(
    () => filterHotspots(document.hotspots, settings.filters),
    [document.hotspots, settings.filters]
  );
  const index = useMemo(() => new HotspotIndex(filtered), [filtered]);

  const zoomedOut = region.latitudeDelta > 6;
  const visible = useMemo(() => {
    const items = index.hotspotsInRegion(region, MAX_MARKERS);
    if (!zoomedOut) return items;
    return items.filter((hotspot) => hotspot.level === 'alto' || hotspot.level === 'critico');
  }, [index, region, zoomedOut]);

  const mapHotspots = useMemo(() => {
    if (!selected) return visible;
    return visible.some((hotspot) => hotspot.id === selected.id)
      ? visible
      : [...visible, selected];
  }, [visible, selected]);

  const availableUfs = useMemo(
    () => [...new Set(document.hotspots.map((hotspot) => hotspot.uf))].sort(),
    [document.hotspots]
  );
  const availableBrs = useMemo(
    () => [...new Set(document.hotspots.map((hotspot) => hotspot.br))].sort((a, b) => a - b),
    [document.hotspots]
  );

  const filterSummary = [
    settings.filters.uf ?? 'Todas as UFs',
    settings.filters.br ? `BR-${settings.filters.br}` : 'Todas as BRs',
    `nível ${levelLabel(settings.filters.minLevel).toLowerCase()}+`,
  ].join(' · ');

  const selectHotspot = (hotspot: Hotspot) => {
    setSelectedState(hotspot);
    setDismissedFocusToken(focusToken);
  };

  const closeSelected = () => {
    setSelectedState(null);
    setDismissedFocusToken(focusToken);
  };

  const recenterToUser = async () => {
    if (userRegion) {
      setUserFocusToken((value) => value + 1);
      return;
    }
    try {
      let permission = await Location.getForegroundPermissionsAsync();
      if (!permission.granted && permission.canAskAgain) {
        permission = await Location.requestForegroundPermissionsAsync();
      }
      if (!permission.granted) return;
      const position = await Location.getCurrentPositionAsync({
        accuracy: Location.Accuracy.Balanced,
      });
      const next: GeoRegion = {
        latitude: position.coords.latitude,
        longitude: position.coords.longitude,
        latitudeDelta: 0.15,
        longitudeDelta: 0.15,
      };
      setUserRegion(next);
      setInitialUserRegion(next);
      setUserFocusToken((value) => value + 1);
    } catch {
      // Sem posição disponível: mantém a câmera onde está.
    }
  };

  if (!ready) {
    return (
      <View style={[styles.loading, { backgroundColor: colors.background }]}>
        <BrandMark size={52} color={colors.primary} />
        <ActivityIndicator size="large" color={colors.primary} />
        <Text style={[styles.loadingText, { color: colors.textMuted }]}>Carregando hotspots…</Text>
      </View>
    );
  }

  return (
    <View style={[styles.container, { backgroundColor: colors.background }]}>
      {document.meta.fonte === 'sintetico' ? <DemoBanner /> : null}
      <View style={styles.mapWrapper}>
        <LeafletMap
          hotspots={mapHotspots}
          selected={selected}
          focus={targetRegion ?? initialUserRegion}
          focusKey={focusToken}
          colorForLevel={levelColor}
          backgroundColor={colors.background}
          onSelect={selectHotspot}
          onRegionChange={setRegion}
          userPosition={userRegion}
          userFocusToken={userFocusToken}
        />

        <View style={[styles.mapTop, { top: insets.top + 12 }]}>
          <View
            style={[
              styles.summaryCard,
              { backgroundColor: colors.mapOverlay, borderColor: colors.overlayBorder },
              cardShadow,
            ]}
          >
            <View style={styles.summaryText}>
              <Text style={[styles.summaryTitle, { color: colors.text }]}>
                {visible.length} trechos no mapa
              </Text>
              <Text
                style={[styles.summarySubtitle, { color: colors.textMuted }]}
                numberOfLines={1}
              >
                {filterSummary}
              </Text>
            </View>
            <Pressable
              onPress={() => setFilterOpen(true)}
              style={[styles.filterButton, { backgroundColor: colors.primary }]}
              accessibilityRole="button"
              accessibilityLabel="Abrir filtros"
            >
              <Ionicons name="options-outline" size={16} color={colors.primaryText} />
              <Text style={[styles.filterText, { color: colors.primaryText }]}>Filtros</Text>
            </Pressable>
          </View>

          <View style={styles.infoRow}>
            <View
              style={[
                styles.legendCard,
                { backgroundColor: colors.mapOverlay, borderColor: colors.overlayBorder },
                cardShadow,
              ]}
            >
              <View style={styles.legendGrid}>
                {levelOrder.map((level) => (
                  <View key={level} style={styles.legendItem}>
                    <View style={[styles.legendDot, { backgroundColor: levelColor(level) }]} />
                    <Text style={[styles.legendText, { color: colors.text }]} numberOfLines={1}>
                      {levelLabel(level)}
                    </Text>
                  </View>
                ))}
              </View>
            </View>

            <Pressable
              onPress={() => {
                void recenterToUser();
              }}
              style={[
                styles.recenter,
                { backgroundColor: colors.mapOverlay, borderColor: colors.overlayBorder },
                cardShadow,
              ]}
              accessibilityRole="button"
              accessibilityLabel="Centralizar na minha localização"
            >
              <Ionicons name="locate" size={22} color={colors.primary} />
            </Pressable>
          </View>
        </View>

        {visible.length === 0 ? (
          <View
            style={[
              styles.empty,
              { backgroundColor: colors.mapOverlay, borderColor: colors.border },
            ]}
          >
            <Text style={[styles.emptyText, { color: colors.text }]}>
              Nenhum hotspot nesta área. Afaste o mapa ou ajuste os filtros.
            </Text>
          </View>
        ) : null}

        {selected ? (
          <View style={[styles.sheet, { backgroundColor: colors.surface }]}>
            <View style={[styles.handle, { backgroundColor: colors.border }]} />
            <Pressable
              accessibilityLabel="Fechar detalhes"
              style={[styles.sheetClose, { backgroundColor: colors.surfaceAlt }]}
              onPress={closeSelected}
            >
              <Ionicons name="close" size={18} color={colors.text} />
            </Pressable>
            <View style={styles.sheetTitleRow}>
              <View style={styles.sheetTitleWrap}>
                <LevelBadge level={selected.level} />
                <Text style={[styles.sheetTitle, { color: colors.text }]} numberOfLines={1}>
                  BR-{selected.br} · {formatKmRange(selected)}
                </Text>
                <Text style={[styles.sheetSubtitle, { color: colors.textMuted }]}>
                  {selected.uf} · {selected.municipio || '—'}
                </Text>
              </View>
              <View style={[styles.scoreBox, { backgroundColor: colors.primary }]}>
                <Text style={styles.scoreValue}>{selected.score}</Text>
                <Text style={styles.scoreMax}>/100</Text>
              </View>
            </View>
            <Text style={[styles.accidentTotal, { color: colors.text }]}>
              <Text style={styles.accidentStrong}>{selected.n_acidentes} acidentes</Text> no trecho
            </Text>
            <View style={[styles.miniStats, { backgroundColor: colors.background }]}>
              {[
                { label: 'mortos', value: selected.mortos },
                { label: 'fer. graves', value: selected.feridos_graves },
                { label: 'fer. leves', value: selected.feridos_leves },
              ].map((item, position) => (
                <View
                  key={item.label}
                  style={[
                    styles.miniStat,
                    position > 0 && {
                      borderLeftWidth: StyleSheet.hairlineWidth,
                      borderLeftColor: colors.border,
                    },
                  ]}
                >
                  <Text style={[styles.miniValue, { color: colors.text }]}>{item.value}</Text>
                  <Text style={[styles.miniLabel, { color: colors.textMuted }]}>{item.label}</Text>
                </View>
              ))}
            </View>
            <View style={styles.sheetButtons}>
              <Pressable
                onPress={closeSelected}
                style={[styles.secondaryBtn, { borderColor: colors.border }]}
                accessibilityRole="button"
              >
                <Text style={[styles.buttonText, { color: colors.text }]}>Fechar</Text>
              </Pressable>
              <Pressable
                onPress={() => router.push(`/hotspot/${selected.id}`)}
                style={[styles.primaryBtn, { backgroundColor: colors.primary }]}
                accessibilityRole="button"
              >
                <Text style={[styles.buttonText, { color: colors.primaryText }]}>
                  Ver detalhes
                </Text>
              </Pressable>
            </View>
          </View>
        ) : null}
      </View>

      <FilterModal
        visible={filterOpen}
        onClose={() => setFilterOpen(false)}
        filters={settings.filters}
        onChange={updateFilters}
        ufs={availableUfs}
        brs={availableBrs}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
  },
  mapWrapper: {
    flex: 1,
  },
  loading: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    gap: 12,
  },
  loadingText: {
    fontSize: 13,
    fontWeight: '600',
  },
  mapTop: {
    position: 'absolute',
    zIndex: 3,
    left: 12,
    right: 12,
  },
  summaryCard: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: 10,
    minHeight: 68,
    paddingVertical: 10,
    paddingLeft: 16,
    paddingRight: 10,
    borderWidth: 1,
    borderRadius: 20,
  },
  summaryText: {
    flex: 1,
    minWidth: 0,
  },
  summaryTitle: {
    fontSize: 16,
    fontWeight: '800',
    letterSpacing: -0.35,
  },
  summarySubtitle: {
    marginTop: 4,
    fontSize: 9,
  },
  filterButton: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    minHeight: 44,
    paddingHorizontal: 13,
    borderRadius: 15,
  },
  filterText: {
    fontSize: 11,
    fontWeight: '800',
  },
  infoRow: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    gap: 9,
    marginTop: 9,
  },
  legendCard: {
    flex: 1,
    padding: 10,
    borderWidth: 1,
    borderRadius: 18,
  },
  legendGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    rowGap: 5,
  },
  legendItem: {
    width: '50%',
    flexDirection: 'row',
    alignItems: 'center',
    gap: 5,
    paddingRight: 4,
  },
  legendDot: {
    width: 7,
    height: 7,
    borderRadius: 4,
  },
  legendText: {
    flexShrink: 1,
    fontSize: 8,
    fontWeight: '700',
  },
  recenter: {
    width: 48,
    height: 48,
    borderRadius: 24,
    borderWidth: 1,
    alignItems: 'center',
    justifyContent: 'center',
  },
  empty: {
    position: 'absolute',
    left: 24,
    right: 24,
    bottom: 24,
    borderWidth: 1,
    borderRadius: radius.md,
    padding: 14,
  },
  emptyText: {
    fontSize: 12,
    lineHeight: 17,
    textAlign: 'center',
  },
  sheet: {
    position: 'absolute',
    zIndex: 8,
    left: 0,
    right: 0,
    bottom: 0,
    paddingTop: 9,
    paddingHorizontal: 20,
    paddingBottom: 18,
    borderTopLeftRadius: 25,
    borderTopRightRadius: 25,
    shadowColor: '#071A4D',
    shadowOpacity: 0.16,
    shadowRadius: 28,
    shadowOffset: { width: 0, height: -8 },
    elevation: 12,
  },
  handle: {
    width: 42,
    height: 4,
    borderRadius: 4,
    alignSelf: 'center',
    marginBottom: 13,
  },
  sheetClose: {
    position: 'absolute',
    right: 16,
    top: 14,
    zIndex: 2,
    width: 36,
    height: 36,
    borderRadius: 18,
    alignItems: 'center',
    justifyContent: 'center',
  },
  sheetTitleRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: 12,
  },
  sheetTitleWrap: {
    flex: 1,
    paddingRight: 30,
  },
  sheetTitle: {
    marginTop: 7,
    marginBottom: 1,
    fontSize: 20,
    fontWeight: '800',
    letterSpacing: -0.6,
  },
  sheetSubtitle: {
    fontSize: 12,
  },
  scoreBox: {
    width: 64,
    height: 64,
    borderRadius: 19,
    alignItems: 'center',
    justifyContent: 'center',
    marginRight: 44,
  },
  scoreValue: {
    color: '#FFFFFF',
    fontSize: 25,
    fontWeight: '800',
    lineHeight: 25,
  },
  scoreMax: {
    color: 'rgba(255,255,255,0.75)',
    fontSize: 9,
  },
  accidentTotal: {
    marginTop: 12,
    marginBottom: 10,
    fontSize: 13,
  },
  accidentStrong: {
    fontSize: 18,
    fontWeight: '800',
  },
  miniStats: {
    flexDirection: 'row',
    borderRadius: 13,
    marginBottom: 14,
  },
  miniStat: {
    flex: 1,
    alignItems: 'center',
    paddingVertical: 9,
    paddingHorizontal: 4,
  },
  miniValue: {
    fontSize: 16,
    fontWeight: '800',
  },
  miniLabel: {
    marginTop: 1,
    fontSize: 10,
  },
  sheetButtons: {
    flexDirection: 'row',
    gap: 9,
  },
  primaryBtn: {
    flex: 0.8,
    minHeight: 48,
    borderRadius: 17,
    alignItems: 'center',
    justifyContent: 'center',
  },
  secondaryBtn: {
    flex: 1.2,
    minHeight: 48,
    borderRadius: 17,
    borderWidth: 1.5,
    alignItems: 'center',
    justifyContent: 'center',
  },
  buttonText: {
    fontSize: 12,
    fontWeight: '800',
  },
});
