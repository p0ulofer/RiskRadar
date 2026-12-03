import Ionicons from '@expo/vector-icons/Ionicons';
import { useRouter } from 'expo-router';
import {
  Linking,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
} from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { BrandMark } from '@/components/BrandMark';
import { formatDate } from '@/lib/format';
import { useScreenStatusBar } from '@/lib/status-bar';
import { useData } from '@/store/data';
import { cardShadow, useTheme } from '@/theme';

const PRF_URL =
  'https://www.gov.br/prf/pt-br/acesso-a-informacao/dados-abertos/dados-abertos-da-prf';

export default function AboutScreen() {
  const router = useRouter();
  const insets = useSafeAreaInsets();
  const { colors } = useTheme();
  useScreenStatusBar('light');
  const { document, source } = useData();
  const hasInfra = document.hotspots.some((hotspot) => hotspot.infra !== undefined);

  const goBack = () => {
    if (router.canGoBack()) router.back();
    else router.replace('/');
  };

  return (
    <View style={[styles.container, { backgroundColor: colors.background }]}>
      <View
        style={[
          styles.header,
          { backgroundColor: colors.primary, paddingTop: Math.max(insets.top, 14) + 6 },
        ]}
      >
        <Pressable accessibilityLabel="Voltar" onPress={goBack} style={styles.backButton}>
          <Ionicons name="arrow-back" size={22} color="#FFFFFF" />
        </Pressable>
        <Text style={styles.headerTitle}>Sobre o RiskRadar</Text>
      </View>

      <ScrollView contentContainerStyle={styles.content} showsVerticalScrollIndicator={false}>
        <View style={[styles.logoCard, { backgroundColor: colors.surface }]}>
          <View style={[styles.logoMark, { backgroundColor: colors.primary }]}>
            <BrandMark size={24} color="#FFFFFF" />
          </View>
          <Text style={[styles.logoText, { color: colors.primary }]}>RiskRadar</Text>
        </View>

        <Text style={[styles.lead, { color: colors.text }]}>
          Informação simples para decisões mais seguras nas rodovias do Nordeste.
        </Text>

        <View style={styles.section}>
          <Text style={[styles.sectionTitle, { color: colors.text }]}>De onde vêm os dados</Text>
          <Text style={[styles.body, { color: colors.textMuted }]}>
            Os hotspots usam dados abertos de acidentes da Polícia Rodoviária Federal (PRF),
            consolidados por trecho de rodovia. O recorte atual é o Nordeste, com dados de 2022 a
            2026.
          </Text>
          <Pressable
            onPress={() => Linking.openURL(PRF_URL)}
            accessibilityRole="link"
            style={styles.linkRow}
          >
            <Ionicons name="open-outline" size={16} color={colors.primary} />
            <Text style={[styles.link, { color: colors.primary }]}>
              Abrir portal de dados abertos da PRF
            </Text>
          </Pressable>
        </View>

        <View style={[styles.dataCard, { backgroundColor: colors.surface }]}>
          <View style={styles.dataRow}>
            <Text style={[styles.dataLabel, { color: colors.textMuted }]}>Fonte atual</Text>
            <Text style={[styles.dataValue, { color: colors.text }]}>
              {document.meta.fonte === 'prf' ? 'PRF (dados reais)' : 'Demonstração (sintética)'}
            </Text>
          </View>
          <View style={[styles.dataRow, { borderTopColor: colors.border }]}>
            <Text style={[styles.dataLabel, { color: colors.textMuted }]}>Versão dos dados</Text>
            <Text style={[styles.dataValue, { color: colors.text }]}>
              {document.meta.data_version}
            </Text>
          </View>
          <View style={[styles.dataRow, { borderTopColor: colors.border }]}>
            <Text style={[styles.dataLabel, { color: colors.textMuted }]}>Gerado em</Text>
            <Text style={[styles.dataValue, { color: colors.text }]}>
              {formatDate(document.meta.generated_at)}
            </Text>
          </View>
          <View style={[styles.dataRow, { borderTopColor: colors.border }]}>
            <Text style={[styles.dataLabel, { color: colors.textMuted }]}>
              Acidentes considerados
            </Text>
            <Text style={[styles.dataValue, { color: colors.text }]}>
              {document.meta.total_acidentes_considerados.toLocaleString('pt-BR')}
            </Text>
          </View>
          <View style={[styles.dataRow, { borderTopColor: colors.border }]}>
            <Text style={[styles.dataLabel, { color: colors.textMuted }]}>Hotspots gerados</Text>
            <Text style={[styles.dataValue, { color: colors.text }]}>
              {document.meta.total_hotspots.toLocaleString('pt-BR')}
            </Text>
          </View>
          <View style={[styles.dataRow, { borderTopColor: colors.border }]}>
            <Text style={[styles.dataLabel, { color: colors.textMuted }]}>Origem no aparelho</Text>
            <Text style={[styles.dataValue, { color: colors.text }]}>
              {source === 'cache' ? 'Cache atualizado' : 'Dados embarcados'}
            </Text>
          </View>
        </View>

        <View style={styles.section}>
          <Text style={[styles.sectionTitle, { color: colors.text }]}>
            Como o risco é calculado
          </Text>
          <Text style={[styles.body, { color: colors.textMuted }]}>
            Cada acidente recebe pontos inspirados na Unidade Padrão de Severidade (UPS) da PRF: 1
            ponto para acidente sem vítimas, 4 pontos com feridos e 13 pontos com mortos.
          </Text>
          <Text style={[styles.body, { color: colors.textMuted }]}>
            Os acidentes são agrupados por rodovia (UF + BR) em trechos de até 300 m, com no mínimo
            5 acidentes por trecho. O score é a soma dos pontos e os níveis usam percentis: crítico
            (p95), alto (p80), médio (p50) e baixo (abaixo de p50).
          </Text>
          <Text style={[styles.body, { color: colors.textMuted }]}>
            O raio exibido é o percentil 90 das distâncias dos acidentes ao centro do trecho,
            limitado entre 100 e 500 metros.
          </Text>
        </View>

        <View style={styles.section}>
          <Text style={[styles.sectionTitle, { color: colors.text }]}>Limitações</Text>
          <Text style={[styles.body, { color: colors.textMuted }]}>
            Condições da via mudam. Dados históricos indicam padrões, mas não preveem um acidente.
            As coordenadas da PRF podem ter imprecisão e 2026 é um ano parcial.
          </Text>
        </View>

        {hasInfra ? (
          <View style={styles.section}>
            <Text style={[styles.sectionTitle, { color: colors.text }]}>
              Infraestrutura no entorno
            </Text>
            <Text style={[styles.body, { color: colors.textMuted }]}>
              Quando disponível, os detalhes do trecho mostram semáforos, faixas de pedestre,
              redutores de velocidade e câmeras num raio de 100 m além do hotspot. Os dados vêm do
              OpenStreetMap e podem estar incompletos ou desatualizados.
            </Text>
            <Text style={[styles.body, { color: colors.textMuted }]}>
              © colaboradores do OpenStreetMap, disponibilizado sob a licença ODbL.
            </Text>
          </View>
        ) : null}

        <View
          style={[
            styles.safetyCard,
            { backgroundColor: colors.surface, borderLeftColor: colors.primary },
          ]}
        >
          <Ionicons name="shield-checkmark-outline" size={26} color={colors.primary} />
          <View style={styles.safetyText}>
            <Text style={[styles.safetyTitle, { color: colors.text }]}>
              Segurança em primeiro lugar
            </Text>
            <Text style={[styles.safetyBody, { color: colors.textMuted }]}>
              Planeje antes de sair. Não interaja com o aplicativo enquanto estiver dirigindo.
            </Text>
          </View>
        </View>

        <View style={styles.section}>
          <Text style={[styles.sectionTitle, { color: colors.text }]}>Atribuições</Text>
          <Text style={[styles.body, { color: colors.textMuted }]}>
            Mapa © colaboradores do OpenStreetMap{'\n'}
            Dados históricos © PRF
          </Text>
        </View>

        <Text style={[styles.footer, { color: colors.textMuted }]}>
          RiskRadar 1.0.0 · React Native + Expo · dados processados com Python
        </Text>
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
    gap: 12,
    paddingHorizontal: 16,
    paddingBottom: 14,
  },
  backButton: {
    width: 42,
    height: 42,
    borderRadius: 13,
    backgroundColor: 'rgba(255,255,255,0.12)',
    alignItems: 'center',
    justifyContent: 'center',
  },
  headerTitle: {
    color: '#FFFFFF',
    fontSize: 17,
    fontWeight: '800',
    letterSpacing: -0.3,
  },
  content: {
    padding: 20,
    paddingBottom: 60,
  },
  logoCard: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
    alignSelf: 'flex-start',
    paddingVertical: 10,
    paddingLeft: 10,
    paddingRight: 16,
    borderRadius: 16,
    ...cardShadow,
    shadowOpacity: 0.06,
    shadowRadius: 12,
    elevation: 2,
  },
  logoMark: {
    width: 38,
    height: 38,
    borderRadius: 12,
    alignItems: 'center',
    justifyContent: 'center',
  },
  logoText: {
    fontSize: 18,
    fontWeight: '800',
    letterSpacing: -0.5,
  },
  lead: {
    marginTop: 22,
    marginBottom: 8,
    fontSize: 20,
    fontWeight: '800',
    lineHeight: 27,
    letterSpacing: -0.5,
  },
  section: {
    marginTop: 25,
  },
  sectionTitle: {
    marginBottom: 8,
    fontSize: 14,
    fontWeight: '800',
  },
  body: {
    fontSize: 12,
    lineHeight: 20,
    marginBottom: 8,
  },
  linkRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 6,
    marginTop: 2,
  },
  link: {
    fontSize: 11,
    fontWeight: '800',
  },
  dataCard: {
    marginTop: 16,
    paddingHorizontal: 16,
    borderRadius: 18,
    ...cardShadow,
    shadowOpacity: 0.05,
    shadowRadius: 12,
    elevation: 2,
  },
  dataRow: {
    flexDirection: 'row',
    alignItems: 'baseline',
    justifyContent: 'space-between',
    gap: 12,
    paddingVertical: 11,
    borderTopWidth: StyleSheet.hairlineWidth,
  },
  dataLabel: {
    fontSize: 10,
  },
  dataValue: {
    flexShrink: 1,
    textAlign: 'right',
    fontSize: 11,
    fontWeight: '700',
  },
  safetyCard: {
    flexDirection: 'row',
    gap: 12,
    marginTop: 26,
    padding: 17,
    borderLeftWidth: 5,
    borderRadius: 8,
    borderTopRightRadius: 18,
    borderBottomRightRadius: 18,
    ...cardShadow,
    shadowOpacity: 0.06,
    shadowRadius: 14,
    elevation: 2,
  },
  safetyText: {
    flex: 1,
  },
  safetyTitle: {
    fontSize: 12,
    fontWeight: '800',
  },
  safetyBody: {
    marginTop: 6,
    fontSize: 10,
    lineHeight: 15,
  },
  footer: {
    marginTop: 30,
    fontSize: 9,
  },
});
