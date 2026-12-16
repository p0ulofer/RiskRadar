import { formatDistance, formatKmRange, levelLabel, plural } from '@/lib/format';
import { haversineMeters } from '@/lib/geo';
import type { GeoPoint, Hotspot } from '@/types/hotspots';

export const NEARBY_NOTIFICATION_ID = 'riskradar-nearby-hotspot';
export const NEARBY_NOTIFICATION_CATEGORY = 'riskradar-nearby-actions';
export const NEARBY_ACTION_OPEN = 'open-hotspot';
export const NEARBY_ACTION_SILENCE = 'silence-1h';

export const SILENCE_DURATION_MS = 60 * 60 * 1000;
export const DISTANCE_CHANGE_THRESHOLD_M = 100;
export const MIN_UPDATE_INTERVAL_MS = 30 * 1000;

export interface NearestHotspotResult {
  hotspot: Hotspot;
  distanceM: number;
}

export interface UpdateCheckParams {
  previousHotspotId: string | null;
  previousDistanceM: number | null;
  previousUpdatedAt: number | null;
  nextHotspotId: string;
  nextDistanceM: number;
  silencedUntil: number | null;
  now: number;
  minIntervalMs?: number;
  distanceThresholdM?: number;
}

export interface FormattedNearbyNotification {
  title: string;
  subtitle: string;
  body: string;
}

/** Retorna o hotspot mais próximo da posição informada, ou null se a lista estiver vazia. */
export function findNearestHotspot(
  position: GeoPoint,
  hotspots: readonly Hotspot[]
): NearestHotspotResult | null {
  let nearest: NearestHotspotResult | null = null;
  for (const hotspot of hotspots) {
    const distanceM = haversineMeters(position, {
      latitude: hotspot.lat,
      longitude: hotspot.lng,
    });
    if (!nearest || distanceM < nearest.distanceM) {
      nearest = { hotspot, distanceM };
    }
  }
  return nearest;
}

export function isSilenced(silencedUntil: number | null, now: number): boolean {
  return silencedUntil !== null && now < silencedUntil;
}

export function computeSilenceUntil(now: number): number {
  return now + SILENCE_DURATION_MS;
}

/**
 * Decide se a notificação persistente deve ser atualizada.
 *
 * Regras:
 * - Não atualiza se estiver silenciada.
 * - Atualiza imediatamente na primeira exibição.
 * - Respeita intervalo mínimo entre atualizações.
 * - Atualiza quando o hotspot mais próximo muda ou a distância varia além do limiar.
 */
export function shouldUpdateNearbyNotification({
  previousHotspotId,
  previousDistanceM,
  previousUpdatedAt,
  nextHotspotId,
  nextDistanceM,
  silencedUntil,
  now,
  minIntervalMs = MIN_UPDATE_INTERVAL_MS,
  distanceThresholdM = DISTANCE_CHANGE_THRESHOLD_M,
}: UpdateCheckParams): boolean {
  if (isSilenced(silencedUntil, now)) return false;

  if (previousHotspotId === null || previousDistanceM === null || previousUpdatedAt === null) {
    return true;
  }

  if (now - previousUpdatedAt < minIntervalMs) {
    return false;
  }

  if (previousHotspotId !== nextHotspotId) {
    return true;
  }

  return Math.abs(nextDistanceM - previousDistanceM) >= distanceThresholdM;
}

function mostCriticalPhase(faseDia: Record<string, number>): string | null {
  let bestPhase: string | null = null;
  let bestCount = -1;
  for (const [phase, count] of Object.entries(faseDia)) {
    if (count > bestCount) {
      bestCount = count;
      bestPhase = phase;
    }
  }
  return bestPhase;
}

export function formatNearbyNotification(
  hotspot: Hotspot,
  distanceM: number
): FormattedNearbyNotification {
  const shortText = `BR-${hotspot.br} ${formatKmRange(hotspot)} · ${formatDistance(distanceM)} · ${levelLabel(hotspot.level)}`;
  const injured = hotspot.feridos_graves + hotspot.feridos_leves;
  const victims = `${hotspot.mortos} ${plural(hotspot.mortos, 'morto', 'mortos')}, ${injured} ${plural(injured, 'ferido', 'feridos')}`;
  const topCause = hotspot.top_causas[0]?.nome ?? 'Causa não informada';
  const phase = mostCriticalPhase(hotspot.fase_dia);

  const details = [`Vítimas: ${victims}`, `Causa: ${topCause}`];
  if (phase) details.push(`Fase crítica: ${phase}`);

  return {
    title: 'Trecho de risco mais próximo',
    subtitle: shortText,
    body: `${shortText}\n${details.join(' · ')}`,
  };
}
