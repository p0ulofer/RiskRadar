import Ionicons from '@expo/vector-icons/Ionicons';
import { useRouter } from 'expo-router';
import {
  Alert,
  Linking,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { BrandMark } from '@/components/BrandMark';
import { Toggle } from '@/components/Toggle';
import {
  disableBackgroundNearby,
  enableBackgroundNearby,
  isBackgroundNearbySupported,
} from '@/lib/background-nearby';
import { formatDate, levelLabel } from '@/lib/format';
import { useScreenStatusBar } from '@/lib/status-bar';
import { useAlerts } from '@/store/alerts';
import { useData } from '@/store/data';
import { useSettings, type AlertRadius } from '@/store/settings';
import { levelOrder, useTheme } from '@/theme';
import type { Level } from '@/types/hotspots';

function TinySegment<T extends string | number>({
  options,
  value,
  onChange,
  format,
}: {
  options: T[];
  value: T;
  onChange: (value: T) => void;
  format: (value: T) => string;
}) {
  const { colors } = useTheme();
  return (
    <View style={[styles.tinySegment, { backgroundColor: colors.surfaceAlt }]}>
      {options.map((option) => {
        const active = option === value;
        return (
          <Pressable
            key={String(option)}
            onPress={() => onChange(option)}
            style={[
              styles.tinyOption,
              active && { backgroundColor: colors.primary },
            ]}
            accessibilityRole="button"
            accessibilityState={{ selected: active }}
          >
            <Text
              style={[
                styles.tinyOptionText,
                { color: active ? colors.primaryText : colors.textMuted },
              ]}
            >
              {format(option)}
            </Text>
          </Pressable>
        );
      })}
    </View>
  );
}

export default function SettingsScreen() {
  const router = useRouter();
  const insets = useSafeAreaInsets();
  const { colors } = useTheme();
  useScreenStatusBar('light');
  const { settings, updateSettings, resetSettings } = useSettings();
  const { document, source, refreshing, refresh, clearAndReload, updateConfigured, notice } =
    useData();
  const { alertIssue, notificationStatus, requestNotifications } = useAlerts();

  const setLevel = (level: Level) => updateSettings({ alertMinLevel: level });
  const nearbySupported = isBackgroundNearbySupported();

  const toggleNearbyNotification = async (enabled: boolean) => {
    if (!enabled) {
      await disableBackgroundNearby();
      updateSettings({ nearbyNotificationEnabled: false });
      return;
    }

    if (!nearbySupported) {
      Alert.alert(
        'Recurso indisponível',
        'A notificação persistente em segundo plano funciona apenas no Android com development build (não está disponível no Expo Go ou iOS).'
      );
      return;
    }

    Alert.alert(
      'Monitoramento em segundo plano',
      'O RiskRadar vai solicitar permissão de notificações e de localização (em primeiro e segundo plano) para atualizar o trecho de risco mais próximo enquanto você se desloca. Sua posição fica apenas no aparelho e não é enviada a nenhum servidor.',
      [
        { text: 'Cancelar', style: 'cancel' },
        {
          text: 'Continuar',
          onPress: () => {
            void (async () => {
              const result = await enableBackgroundNearby();
              if (result.ok) {
                updateSettings({ nearbyNotificationEnabled: true });
                return;
              }
              updateSettings({ nearbyNotificationEnabled: false });
              const reasonText =
                result.reason === 'notifications_denied'
                  ? 'Permissão de notificações negada.'
                  : result.reason === 'foreground_denied'
                    ? 'Permissão de localização em primeiro plano negada.'
                    : result.reason === 'background_denied'
                      ? 'Permissão de localização em segundo plano ("Permitir o tempo todo") negada.'
                      : 'Não foi possível iniciar o monitoramento em segundo plano.';
              Alert.alert('Permissão necessária', `${reasonText} Você pode liberar nas configurações do sistema.`, [
                { text: 'Fechar', style: 'cancel' },
                { text: 'Abrir configurações', onPress: () => void Linking.openSettings() },
              ]);
            })();
          },
        },
      ]
    );
  };

  const cycleLevel = () => {
    const current = levelOrder.indexOf(settings.alertMinLevel);
    const next = levelOrder[(current + 1) % levelOrder.length] ?? 'alto';
    setLevel(next);
  };

  const toggleAlerts = async (enabled: boolean) => {
    updateSettings({ alertEnabled: enabled });
    if (enabled) await requestNotifications();
  };

  const onRefresh = async () => {
    await refresh();
  };

  const onClearCache = () => {
    Alert.alert(
      'Limpar cache',
      'Os dados baixados serão removidos e o app voltará ao conjunto embarcado. Deseja continuar?',
      [
        { text: 'Cancelar', style: 'cancel' },
        {
          text: 'Limpar',
          style: 'destructive',
          onPress: () => {
            void clearAndReload();
          },
        },
      ]
    );
  };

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
        <View>
          <Text style={styles.eyebrow}>Preferências</Text>
          <Text style={styles.headerTitle}>Configurações</Text>
        </View>
      </View>

      <ScrollView contentContainerStyle={styles.content} showsVerticalScrollIndicator={false}>
        <Text style={[styles.sectionHeading, { color: colors.textMuted }]}>Alertas</Text>
        <View style={[styles.card, { backgroundColor: colors.surface }]}>
          <View style={[styles.row, { borderBottomColor: colors.border }]}>
            <View style={styles.rowText}>
              <Text style={[styles.rowTitle, { color: colors.text }]}>Alertas de proximidade</Text>
              <Text style={[styles.rowHint, { color: colors.textMuted }]}>Avisar antes do trecho</Text>
            </View>
            <Toggle
              value={settings.alertEnabled}
              onValueChange={(value) => {
                void toggleAlerts(value);
              }}
              accessibilityLabel="Ativar alertas"
            />
          </View>

          <View style={[styles.row, { borderBottomColor: colors.border }]}>
            <View style={styles.rowText}>
              <Text style={[styles.rowTitle, { color: colors.text }]}>
                Notificação de trecho próximo
              </Text>
              <Text style={[styles.rowHint, { color: colors.textMuted }]}>
                {nearbySupported
                  ? 'Mostra o trecho mais próximo em segundo plano. Sua localização fica no aparelho e não é enviada a nenhum servidor.'
                  : 'Indisponível no Expo Go e no iOS (requer Android com development build).'}
              </Text>
            </View>
            <Toggle
              value={nearbySupported && settings.nearbyNotificationEnabled}
              disabled={!nearbySupported}
              onValueChange={(value) => {
                void toggleNearbyNotification(value);
              }}
              accessibilityLabel="Notificação de trecho próximo"
            />
          </View>

          <View style={[styles.block, { borderBottomColor: colors.border }]}>
            <Text style={[styles.blockTitle, { color: colors.text }]}>Raio do alerta</Text>
            <TinySegment<AlertRadius>
              options={[500, 1000, 2000]}
              value={settings.alertRadiusM}
              onChange={(value) => updateSettings({ alertRadiusM: value })}
              format={(value) => (value < 1000 ? `${value} m` : `${value / 1000} km`)}
            />
          </View>

          <View style={[styles.row, { borderBottomColor: colors.border }]}>
            <View style={styles.rowText}>
              <Text style={[styles.rowTitle, { color: colors.text }]}>Nível mínimo</Text>
              <Text style={[styles.rowHint, { color: colors.textMuted }]}>
                Toque para alterar o nível dos avisos
              </Text>
            </View>
            <Pressable
              onPress={cycleLevel}
              style={styles.rowValue}
              accessibilityRole="button"
              accessibilityLabel="Alterar nível mínimo de alerta"
            >
              <Text style={[styles.rowValueText, { color: colors.primary }]}>
                {levelLabel(settings.alertMinLevel)}
              </Text>
              <Ionicons name="chevron-forward" size={16} color={colors.primary} />
            </Pressable>
          </View>

          <View style={[styles.row, { borderBottomColor: colors.border }]}>
            <View style={styles.rowText}>
              <Text style={[styles.rowTitle, { color: colors.text }]}>Alertas por voz</Text>
              <Text style={[styles.rowHint, { color: colors.textMuted }]}>
                Português (Brasil)
              </Text>
            </View>
            <Toggle
              value={settings.voiceEnabled}
              onValueChange={(value) => updateSettings({ voiceEnabled: value })}
              accessibilityLabel="Alerta por voz"
            />
          </View>

          <View style={styles.cardNote}>
            <Text style={[styles.hint, { color: colors.textMuted }]}>
              Notificações do sistema:{' '}
              {notificationStatus === 'granted'
                ? 'permitidas'
                : notificationStatus === 'unavailable'
                  ? 'indisponíveis neste ambiente'
                  : 'não permitidas'}
              . O banner no app continua funcionando; a notificação do sistema pode não aparecer.
            </Text>
            {alertIssue ? (
              <Text style={[styles.issue, { color: colors.warning }]}>{alertIssue}</Text>
            ) : null}
          </View>
        </View>

        <Text style={[styles.sectionHeading, { color: colors.textMuted }]}>Dados</Text>
        <View style={[styles.card, { backgroundColor: colors.surface }]}>
          <View style={[styles.row, { borderBottomColor: colors.border }]}>
            <View style={styles.rowText}>
              <Text style={[styles.rowTitle, { color: colors.text }]}>Base de hotspots</Text>
              <Text style={[styles.rowHint, { color: colors.textMuted }]}>
                {document.meta.fonte === 'prf' ? 'PRF' : 'Demonstração'} · versão{' '}
                {document.meta.data_version}
              </Text>
            </View>
            <Pressable
              onPress={onRefresh}
              disabled={refreshing}
              style={styles.rowValue}
              accessibilityRole="button"
            >
              <Text style={[styles.rowValueText, { color: colors.primary }]}>
                {refreshing ? 'Atualizando…' : 'Atualizar agora'}
              </Text>
            </Pressable>
          </View>

          <View style={[styles.row, { borderBottomColor: colors.border }]}>
            <View style={styles.rowText}>
              <Text style={[styles.rowTitle, { color: colors.text }]}>Armazenamento offline</Text>
              <Text style={[styles.rowHint, { color: colors.textMuted }]}>
                {source === 'cache' ? 'Cache do aparelho' : 'Dados embarcados'}
              </Text>
            </View>
            <Pressable onPress={onClearCache} style={styles.rowValue} accessibilityRole="button">
              <Text style={[styles.rowValueText, { color: colors.primary }]}>Limpar cache</Text>
            </Pressable>
          </View>

          <View style={styles.infoList}>
            <View style={styles.infoRow}>
              <Text style={[styles.infoLabel, { color: colors.textMuted }]}>Gerado em</Text>
              <Text style={[styles.infoValue, { color: colors.text }]}>
                {formatDate(document.meta.generated_at)}
              </Text>
            </View>
            <View style={styles.infoRow}>
              <Text style={[styles.infoLabel, { color: colors.textMuted }]}>Hotspots</Text>
              <Text style={[styles.infoValue, { color: colors.text }]}>
                {document.meta.total_hotspots} · {document.meta.total_acidentes_considerados}{' '}
                acidentes
              </Text>
            </View>
            <View style={styles.infoRow}>
              <Text style={[styles.infoLabel, { color: colors.textMuted }]}>Origem atual</Text>
              <Text style={[styles.infoValue, { color: colors.text }]}>
                {source === 'cache' ? 'Cache do aparelho' : 'Seed embarcado'}
              </Text>
            </View>
          </View>

          {notice ? (
            <View style={styles.cardNote}>
              <Text style={[styles.hint, { color: colors.primary }]}>{notice}</Text>
            </View>
          ) : null}
        </View>

        <Pressable
          onPress={() => router.push('/about')}
          style={[styles.settingsLink, { backgroundColor: colors.surface }]}
          accessibilityRole="button"
        >
          <Ionicons name="information-circle-outline" size={20} color={colors.primary} />
          <Text style={[styles.settingsLinkText, { color: colors.primary }]}>
            Sobre e metodologia
          </Text>
          <Ionicons name="chevron-forward" size={18} color={colors.primary} />
        </Pressable>

        <Pressable
          onPress={resetSettings}
          style={styles.restore}
          accessibilityRole="button"
        >
          <Text style={[styles.restoreText, { color: colors.danger }]}>
            Restaurar padrões
          </Text>
        </Pressable>

        <Text style={[styles.version, { color: colors.textMuted }]}>RiskRadar 1.0.0</Text>
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
  },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 14,
    paddingHorizontal: 20,
    paddingBottom: 24,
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
  eyebrow: {
    color: '#FFFFFF',
    fontSize: 10,
    fontWeight: '800',
    textTransform: 'uppercase',
    letterSpacing: 0.8,
  },
  headerTitle: {
    marginTop: 3,
    color: '#FFFFFF',
    fontSize: 22,
    fontWeight: '800',
    letterSpacing: -0.6,
  },
  content: {
    padding: 14,
    paddingBottom: 32,
  },
  sectionHeading: {
    marginTop: 20,
    marginBottom: 9,
    marginHorizontal: 5,
    fontSize: 11,
    fontWeight: '800',
    textTransform: 'uppercase',
    letterSpacing: 0.7,
  },
  card: {
    borderRadius: 20,
    paddingHorizontal: 15,
    overflow: 'hidden',
  },
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: 12,
    minHeight: 66,
    borderBottomWidth: StyleSheet.hairlineWidth,
  },
  rowText: {
    flex: 1,
    paddingVertical: 10,
  },
  rowTitle: {
    fontSize: 12,
    fontWeight: '800',
  },
  rowHint: {
    marginTop: 4,
    fontSize: 9,
    lineHeight: 13,
  },
  rowValue: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 3,
    paddingVertical: 9,
    paddingLeft: 8,
  },
  rowValueText: {
    fontSize: 10,
    fontWeight: '800',
  },
  block: {
    paddingVertical: 15,
    borderBottomWidth: StyleSheet.hairlineWidth,
  },
  blockTitle: {
    fontSize: 12,
    fontWeight: '800',
  },
  tinySegment: {
    flexDirection: 'row',
    marginTop: 11,
    padding: 4,
    borderRadius: 15,
  },
  tinyOption: {
    flex: 1,
    minHeight: 35,
    borderRadius: 10,
    alignItems: 'center',
    justifyContent: 'center',
  },
  tinyOptionText: {
    fontSize: 10,
    fontWeight: '700',
  },
  infoList: {
    paddingVertical: 14,
    gap: 9,
  },
  infoRow: {
    flexDirection: 'row',
    alignItems: 'baseline',
    justifyContent: 'space-between',
    gap: 12,
  },
  infoLabel: {
    fontSize: 10,
  },
  infoValue: {
    flexShrink: 1,
    textAlign: 'right',
    fontSize: 11,
    fontWeight: '700',
  },
  cardNote: {
    paddingBottom: 15,
    gap: 6,
  },
  hint: {
    fontSize: 9,
    lineHeight: 14,
  },
  issue: {
    fontSize: 10,
    lineHeight: 15,
    fontWeight: '700',
  },
  settingsLink: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
    width: '100%',
    minHeight: 58,
    marginTop: 10,
    paddingHorizontal: 16,
    borderRadius: 18,
  },
  settingsLinkText: {
    flex: 1,
    fontSize: 11,
    fontWeight: '800',
  },
  restore: {
    alignSelf: 'center',
    marginTop: 22,
    marginBottom: 12,
    padding: 6,
  },
  restoreText: {
    fontSize: 11,
    fontWeight: '800',
  },
  version: {
    textAlign: 'center',
    fontSize: 8,
  },
});
