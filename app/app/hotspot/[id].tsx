import Ionicons from '@expo/vector-icons/Ionicons';
import { useLocalSearchParams, useRouter } from 'expo-router';
import { useMemo } from 'react';
import {
  ActivityIndicator,
  Linking,
  Platform,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { BrandMark } from '@/components/BrandMark';
import {
  faseDiaOrdered,
  formatDate,
  formatKmRange,
  levelLabel,
  porAnoOrdered,
} from '@/lib/format';
import { useScreenStatusBar } from '@/lib/status-bar';
import { useData } from '@/store/data';
import { cardShadow, useTheme } from '@/theme';
import type { Hotspot } from '@/types/hotspots';

type IconName = keyof typeof Ionicons.glyphMap;

function iconForType(tipo: string): IconName {
  const value = tipo.toLowerCase();
  if (value.includes('atropel')) return 'walk-outline';
  if (value.includes('colis')) return 'car-outline';
  if (value.includes('capot') || value.includes('tomb')) return 'car-sport-outline';
  if (value.includes('queda')) return 'bicycle-outline';
  if (value.includes('incênd') || value.includes('incend')) return 'flame-outline';
  return 'alert-circle-outline';
}

export default function HotspotDetailsScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const router = useRouter();
  const insets = useSafeAreaInsets();
  useScreenStatusBar('light');
  const { colors, levelColor, levelTextColor } = useTheme();
  const { document, ready } = useData();

  const hotspot: Hotspot | undefined = useMemo(
    () => document.hotspots.find((item) => item.id === id),
    [document.hotspots, id]
  );

  const goBack = () => {
    if (router.canGoBack()) router.back();
    else router.replace('/');
  };

  if (!ready) {
    return (
      <View style={[styles.centered, { backgroundColor: colors.background }]}>
        <BrandMark size={46} color={colors.primary} />
        <ActivityIndicator size="large" color={colors.primary} />
      </View>
    );
  }

  if (!hotspot) {
    return (
      <View style={[styles.centered, { backgroundColor: colors.background }]}>
        <Text style={[styles.notFoundTitle, { color: colors.text }]}>Hotspot não encontrado</Text>
        <Text style={[styles.notFoundText, { color: colors.textMuted }]}>
          Os dados podem ter sido atualizados. Volte ao mapa para escolher outro trecho.
        </Text>
        <Pressable
          onPress={goBack}
          style={[styles.primaryButton, { backgroundColor: colors.primary }]}
        >
          <Text style={[styles.primaryButtonText, { color: colors.primaryText }]}>Voltar</Text>
        </Pressable>
      </View>
    );
  }

  const victims = hotspot.mortos + hotspot.feridos_graves + hotspot.feridos_leves;
  const injured = hotspot.feridos_graves + hotspot.feridos_leves;
  const accidents = Math.max(1, hotspot.n_acidentes);
  const dayItems = faseDiaOrdered(hotspot.fase_dia);
  const dayMax = Math.max(1, ...dayItems.map((item) => item.value));
  const yearItems = porAnoOrdered(hotspot.por_ano);
  const yearMax = Math.max(1, ...yearItems.map((item) => item.value));

  const infraChips: { label: string; value: number }[] = hotspot.infra
    ? [
        { label: 'semáforos', value: hotspot.infra.traffic_signals },
        { label: 'faixas de pedestre', value: hotspot.infra.crossing },
        { label: 'redutores', value: hotspot.infra.traffic_calming },
        { label: 'câmeras', value: hotspot.infra.speed_camera },
      ]
    : [];

  const openInMaps = async () => {
    const coords = `${hotspot.lat},${hotspot.lng}`;
    const label = encodeURIComponent(`BR-${hotspot.br} ${hotspot.municipio}`);
    const nativeUrl =
      Platform.OS === 'ios'
        ? `maps:0,0?q=${label}@${coords}`
        : `geo:${coords}?q=${coords}(${label})`;
    const webUrl = `https://www.google.com/maps/search/?api=1&query=${coords}`;
    try {
      const supported = await Linking.canOpenURL(nativeUrl);
      await Linking.openURL(supported ? nativeUrl : webUrl);
    } catch {
      await Linking.openURL(webUrl);
    }
  };

  return (
    <View style={[styles.container, { backgroundColor: colors.background }]}>
      <ScrollView
        style={{ backgroundColor: colors.background }}
        contentContainerStyle={styles.content}
        showsVerticalScrollIndicator={false}
      >
        <View
          style={[
            styles.header,
            { backgroundColor: colors.primary, paddingTop: Math.max(insets.top, 20) + 8 },
          ]}
        >
          <Pressable
            accessibilityLabel="Voltar"
            onPress={goBack}
            style={styles.backButton}
          >
            <Ionicons name="arrow-back" size={22} color="#FFFFFF" />
          </Pressable>
          <View style={styles.headerText}>
            <Text style={styles.headerEyebrow}>
              BR-{hotspot.br} · {formatKmRange(hotspot)}
            </Text>
            <Text style={styles.headerTitle} numberOfLines={1}>
              {hotspot.municipio || hotspot.uf}/{hotspot.uf}
            </Text>
            <View
              style={[
                styles.headerPill,
                { backgroundColor: hotspot.level === 'baixo' ? '#FFFFFF' : levelColor(hotspot.level) },
              ]}
            >
              <Text
                style={[
                  styles.headerPillText,
                  {
                    color:
                      hotspot.level === 'baixo'
                        ? colors.primary
                        : levelTextColor(hotspot.level),
                  },
                ]}
              >
                {levelLabel(hotspot.level).toUpperCase()}
              </Text>
            </View>
          </View>
          <View
            style={[
              styles.scoreCircle,
              { borderColor: levelColor(hotspot.level) },
            ]}
          >
            <Text style={[styles.scoreValue, { color: colors.primary }]}>{hotspot.score}</Text>
            <Text style={[styles.scoreMax, { color: colors.primary }]}>/100</Text>
          </View>
        </View>

        <View style={styles.body}>
          <View style={[styles.card, { backgroundColor: colors.surface }]}>
            <View style={styles.cardHeading}>
              <Text style={[styles.cardTitle, { color: colors.text }]}>Resumo de vítimas</Text>
              <Text style={[styles.cardHint, { color: colors.textMuted }]}>
                dados de {formatDate(document.meta.generated_at).split(',')[0]}
              </Text>
            </View>
            <View style={styles.bigStats}>
              {[
                { label: 'vítimas', value: victims },
                { label: 'feridos', value: injured },
                { label: 'mortos', value: hotspot.mortos },
              ].map((stat, index) => (
                <View
                  key={stat.label}
                  style={[
                    styles.bigStat,
                    index > 0 && {
                      borderLeftWidth: StyleSheet.hairlineWidth,
                      borderLeftColor: colors.border,
                    },
                  ]}
                >
                  <Text style={[styles.bigStatValue, { color: colors.text }]}>{stat.value}</Text>
                  <Text style={[styles.bigStatLabel, { color: colors.textMuted }]}>
                    {stat.label}
                  </Text>
                </View>
              ))}
            </View>
            <Text style={[styles.cardNote, { color: colors.textMuted }]}>
              {hotspot.n_acidentes} acidentes agrupados num raio de {hotspot.radius_m} m ·{' '}
              {hotspot.ilesos} ilesos
            </Text>
          </View>

          <View style={[styles.card, { backgroundColor: colors.surface }]}>
            <Text style={[styles.cardTitle, { color: colors.text }]}>Principais causas</Text>
            {hotspot.top_causas.length === 0 ? (
              <Text style={[styles.cardHint, { color: colors.textMuted }]}>Sem dados</Text>
            ) : (
              hotspot.top_causas.map((item) => {
                const percent = Math.round((item.n / accidents) * 100);
                return (
                  <View key={item.nome} style={styles.barRow}>
                    <View style={styles.barLabelRow}>
                      <Text style={[styles.barLabel, { color: colors.text }]} numberOfLines={2}>
                        {item.nome}
                      </Text>
                      <Text style={[styles.barValue, { color: colors.text }]}>{percent}%</Text>
                    </View>
                    <View style={[styles.barTrack, { backgroundColor: colors.surfaceAlt }]}>
                      <View
                        style={[
                          styles.barFill,
                          {
                            backgroundColor: colors.primary,
                            width: `${Math.max(4, percent)}%`,
                          },
                        ]}
                      />
                    </View>
                  </View>
                );
              })
            )}
          </View>

          <View style={[styles.card, { backgroundColor: colors.surface }]}>
            <Text style={[styles.cardTitle, { color: colors.text }]}>Tipos de acidente</Text>
            {hotspot.top_tipos.length === 0 ? (
              <Text style={[styles.cardHint, { color: colors.textMuted }]}>Sem dados</Text>
            ) : (
              <View style={styles.typeGrid}>
                {hotspot.top_tipos.map((item) => {
                  const percent = Math.round((item.n / accidents) * 100);
                  return (
                    <View
                      key={item.nome}
                      style={[styles.typeTile, { backgroundColor: colors.surfaceAlt }]}
                    >
                      <Ionicons name={iconForType(item.nome)} size={18} color={colors.primary} />
                      <Text style={[styles.typeLabel, { color: colors.text }]} numberOfLines={2}>
                        {item.nome}
                      </Text>
                      <Text style={[styles.typeValue, { color: colors.text }]}>{percent}%</Text>
                    </View>
                  );
                })}
              </View>
            )}
          </View>

          <View style={[styles.card, { backgroundColor: colors.surface }]}>
            <Text style={[styles.cardTitle, { color: colors.text }]}>Fase do dia</Text>
            <View style={styles.dayChart}>
              {dayItems.map((item) => (
                <View key={item.label} style={styles.chartColumn}>
                  <View style={styles.chartBarArea}>
                    <View
                      style={[
                        styles.dayBar,
                        {
                          backgroundColor: colors.primary,
                          height: Math.max(14, Math.round((item.value / dayMax) * 86)),
                        },
                      ]}
                    />
                  </View>
                  <Text
                    style={[styles.chartLabel, { color: colors.textMuted }]}
                    numberOfLines={2}
                  >
                    {item.label}
                  </Text>
                </View>
              ))}
            </View>
          </View>

          <View style={[styles.card, { backgroundColor: colors.surface }]}>
            <View style={styles.cardHeading}>
              <Text style={[styles.cardTitle, { color: colors.text }]}>Acidentes por ano</Text>
              <Text style={[styles.cardHint, { color: colors.textMuted }]}>histórico PRF</Text>
            </View>
            <View style={styles.yearChart}>
              {yearItems.map((item, index) => {
                const last = index === yearItems.length - 1;
                return (
                  <View key={item.label} style={styles.yearColumn}>
                    <Text style={[styles.yearValue, { color: colors.text }]}>{item.value}</Text>
                    <View
                      style={[
                        styles.yearBar,
                        {
                          backgroundColor: last ? colors.primary : colors.surfaceAlt,
                          height: Math.max(10, Math.round((item.value / yearMax) * 80)),
                        },
                      ]}
                    />
                    <Text style={[styles.yearLabel, { color: colors.textMuted }]}>
                      {item.label}
                    </Text>
                  </View>
                );
              })}
            </View>
          </View>

          {hotspot.infra ? (
            <View style={[styles.card, { backgroundColor: colors.surface }]}>
              <Text style={[styles.cardTitle, { color: colors.text }]}>Infraestrutura próxima</Text>
              {infraChips.every((chip) => chip.value === 0) ? (
                <Text style={[styles.cardHint, { color: colors.textMuted }]}>
                  Nenhuma infraestrutura mapeada no entorno deste trecho.
                </Text>
              ) : (
                <View style={styles.infraChips}>
                  {infraChips
                    .filter((chip) => chip.value > 0)
                    .map((chip) => (
                      <View
                        key={chip.label}
                        style={[styles.infraChip, { backgroundColor: colors.surfaceSoft }]}
                      >
                        <Text style={[styles.infraChipText, { color: colors.primary }]}>
                          {chip.value} {chip.label}
                        </Text>
                      </View>
                    ))}
                </View>
              )}
            </View>
          ) : null}

          <View style={styles.linkStack}>
            <Pressable
              onPress={() => {
                void openInMaps();
              }}
              style={[styles.secondaryButton, { borderColor: colors.border }]}
              accessibilityRole="button"
            >
              <Ionicons name="navigate-outline" size={18} color={colors.text} />
              <Text style={[styles.secondaryButtonText, { color: colors.text }]}>
                Abrir em app de mapas
              </Text>
            </Pressable>
            <Pressable
              onPress={() => router.push('/about')}
              style={[styles.secondaryButton, { borderColor: colors.border }]}
              accessibilityRole="button"
            >
              <Ionicons name="information-circle-outline" size={18} color={colors.text} />
              <Text style={[styles.secondaryButtonText, { color: colors.text }]}>
                Como o score é calculado
              </Text>
            </Pressable>
          </View>

          <View style={styles.disclaimer}>
            <Ionicons name="information-circle-outline" size={17} color={colors.textMuted} />
            <Text style={[styles.disclaimerText, { color: colors.textMuted }]}>
              Dados históricos não substituem a atenção ao dirigir nem a sinalização da via.
            </Text>
          </View>
        </View>
      </ScrollView>

      <View
        style={[
          styles.stickyAction,
          {
            backgroundColor: colors.background,
            borderTopColor: colors.border,
            paddingBottom: Math.max(insets.bottom, 14),
          },
        ]}
      >
        <Pressable
          onPress={() =>
            router.dismissTo({
              pathname: '/',
              params: { hotspotId: hotspot.id, focusAt: String(Date.now()) },
            })
          }
          style={[styles.stickyButton, { backgroundColor: colors.primary }]}
          accessibilityRole="button"
          accessibilityLabel="Mostrar este trecho no mapa do RiskRadar"
        >
          <Ionicons name="map-outline" size={20} color={colors.primaryText} />
          <Text style={[styles.stickyButtonText, { color: colors.primaryText }]}>
            Mostrar no mapa
          </Text>
        </Pressable>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
  },
  content: {
    paddingBottom: 104,
  },
  centered: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    padding: 24,
    gap: 12,
  },
  notFoundTitle: {
    fontSize: 18,
    fontWeight: '800',
  },
  notFoundText: {
    fontSize: 13,
    lineHeight: 19,
    textAlign: 'center',
  },
  header: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    gap: 11,
    paddingHorizontal: 20,
    paddingBottom: 25,
    borderBottomLeftRadius: 28,
    borderBottomRightRadius: 28,
  },
  backButton: {
    width: 44,
    height: 44,
    borderRadius: 14,
    backgroundColor: 'rgba(255,255,255,0.12)',
    alignItems: 'center',
    justifyContent: 'center',
  },
  headerText: {
    flex: 1,
    paddingTop: 2,
  },
  headerEyebrow: {
    color: 'rgba(255,255,255,0.75)',
    fontSize: 12,
  },
  headerTitle: {
    marginTop: 3,
    marginBottom: 10,
    color: '#FFFFFF',
    fontSize: 21,
    fontWeight: '800',
    letterSpacing: -0.5,
  },
  headerPill: {
    alignSelf: 'flex-start',
    height: 24,
    paddingHorizontal: 9,
    borderRadius: 8,
    alignItems: 'center',
    justifyContent: 'center',
  },
  headerPillText: {
    fontSize: 10,
    fontWeight: '800',
    letterSpacing: 0.5,
  },
  scoreCircle: {
    width: 64,
    height: 64,
    borderRadius: 32,
    borderWidth: 3,
    backgroundColor: '#FFFFFF',
    alignItems: 'center',
    justifyContent: 'center',
    marginLeft: 'auto',
  },
  scoreValue: {
    fontSize: 25,
    fontWeight: '800',
    lineHeight: 25,
  },
  scoreMax: {
    fontSize: 9,
    opacity: 0.7,
  },
  body: {
    padding: 14,
    gap: 12,
  },
  card: {
    padding: 18,
    borderRadius: 20,
    ...cardShadow,
    shadowOpacity: 0.05,
    shadowRadius: 14,
    elevation: 2,
  },
  cardHeading: {
    flexDirection: 'row',
    alignItems: 'baseline',
    justifyContent: 'space-between',
    gap: 8,
  },
  cardTitle: {
    marginBottom: 15,
    fontSize: 15,
    fontWeight: '800',
    letterSpacing: -0.3,
  },
  cardHint: {
    fontSize: 10,
  },
  cardNote: {
    marginTop: 14,
    fontSize: 10,
    lineHeight: 15,
  },
  bigStats: {
    flexDirection: 'row',
  },
  bigStat: {
    flex: 1,
    paddingLeft: 12,
  },
  bigStatValue: {
    fontSize: 25,
    fontWeight: '800',
    letterSpacing: -1,
  },
  bigStatLabel: {
    fontSize: 11,
  },
  barRow: {
    marginTop: 13,
    gap: 7,
  },
  barLabelRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    gap: 10,
  },
  barLabel: {
    flex: 1,
    fontSize: 11,
  },
  barValue: {
    fontSize: 10,
    fontWeight: '800',
  },
  barTrack: {
    height: 7,
    borderRadius: 6,
    overflow: 'hidden',
  },
  barFill: {
    height: 7,
    borderRadius: 6,
  },
  typeGrid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 8,
  },
  typeTile: {
    width: '48%',
    minHeight: 62,
    padding: 10,
    borderRadius: 13,
    gap: 5,
  },
  typeLabel: {
    fontSize: 10,
    fontWeight: '700',
  },
  typeValue: {
    fontSize: 11,
    fontWeight: '800',
  },
  dayChart: {
    flexDirection: 'row',
    gap: 8,
    height: 130,
    paddingTop: 8,
  },
  chartColumn: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'flex-end',
  },
  chartBarArea: {
    flex: 1,
    width: '100%',
    justifyContent: 'flex-end',
    alignItems: 'center',
  },
  dayBar: {
    width: 25,
    borderTopLeftRadius: 8,
    borderTopRightRadius: 8,
    borderBottomLeftRadius: 3,
    borderBottomRightRadius: 3,
  },
  chartLabel: {
    height: 28,
    marginTop: 7,
    fontSize: 8,
    textAlign: 'center',
  },
  yearChart: {
    flexDirection: 'row',
    alignItems: 'flex-end',
    gap: 11,
    height: 112,
  },
  yearColumn: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'flex-end',
  },
  yearValue: {
    marginBottom: 4,
    fontSize: 9,
    fontWeight: '800',
  },
  yearBar: {
    width: 24,
    borderTopLeftRadius: 7,
    borderTopRightRadius: 7,
    borderBottomLeftRadius: 2,
    borderBottomRightRadius: 2,
  },
  yearLabel: {
    marginTop: 4,
    fontSize: 8,
  },
  infraChips: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 7,
  },
  infraChip: {
    paddingHorizontal: 11,
    paddingVertical: 8,
    borderRadius: 10,
  },
  infraChipText: {
    fontSize: 10,
    fontWeight: '700',
  },
  linkStack: {
    gap: 9,
  },
  secondaryButton: {
    minHeight: 48,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 8,
    borderWidth: 1.5,
    borderRadius: 16,
  },
  secondaryButtonText: {
    fontSize: 12,
    fontWeight: '700',
  },
  disclaimer: {
    flexDirection: 'row',
    alignItems: 'flex-start',
    gap: 7,
    marginHorizontal: 7,
    marginTop: 4,
  },
  disclaimerText: {
    flex: 1,
    fontSize: 10,
    lineHeight: 14,
  },
  stickyAction: {
    position: 'absolute',
    left: 0,
    right: 0,
    bottom: 0,
    paddingHorizontal: 16,
    paddingTop: 11,
    borderTopWidth: StyleSheet.hairlineWidth,
  },
  stickyButton: {
    minHeight: 54,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: 8,
    borderRadius: 17,
  },
  stickyButtonText: {
    fontSize: 13,
    fontWeight: '800',
  },
  primaryButton: {
    minHeight: 50,
    paddingHorizontal: 24,
    borderRadius: 16,
    alignItems: 'center',
    justifyContent: 'center',
  },
  primaryButtonText: {
    fontSize: 13,
    fontWeight: '800',
  },
});
