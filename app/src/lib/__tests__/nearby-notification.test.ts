import {
  computeSilenceUntil,
  DISTANCE_CHANGE_THRESHOLD_M,
  findNearestHotspot,
  formatNearbyNotification,
  isSilenced,
  MIN_UPDATE_INTERVAL_MS,
  shouldUpdateNearbyNotification,
  SILENCE_DURATION_MS,
} from '@/lib/nearby-notification';
import type { Hotspot } from '@/types/hotspots';

function makeHotspot(overrides: Partial<Hotspot> = {}): Hotspot {
  return {
    id: 'hs-1',
    lat: -8.05,
    lng: -34.9,
    radius_m: 500,
    br: 232,
    uf: 'PE',
    municipio: 'Recife',
    km_min: 45,
    km_max: 45,
    n_acidentes: 30,
    mortos: 4,
    feridos_graves: 6,
    feridos_leves: 12,
    ilesos: 10,
    score: 80,
    level: 'critico',
    top_causas: [{ nome: 'Velocidade incompatível', n: 12 }],
    top_tipos: [{ nome: 'Colisão traseira', n: 10 }],
    fase_dia: { 'Plena noite': 15, 'Pleno dia': 10 },
    por_ano: { '2024': 30 },
    ...overrides,
  };
}

describe('nearby-notification', () => {
  it('returns null when hotspot list is empty', () => {
    expect(findNearestHotspot({ latitude: -8.05, longitude: -34.9 }, [])).toBeNull();
  });

  it('selects the nearest hotspot', () => {
    const near = makeHotspot({ id: 'near', lat: -8.051, lng: -34.901 });
    const far = makeHotspot({ id: 'far', lat: -8.2, lng: -35.1 });
    const result = findNearestHotspot({ latitude: -8.05, longitude: -34.9 }, [far, near]);
    expect(result?.hotspot.id).toBe('near');
    expect(result?.distanceM).toBeLessThan(300);
  });

  it('formats title, short text and expanded details', () => {
    const hotspot = makeHotspot();
    const formatted = formatNearbyNotification(hotspot, 1200);
    expect(formatted.title).toBe('Trecho de risco mais próximo');
    expect(formatted.subtitle).toBe('BR-232 km 45 · 1,2 km · Crítico');
    expect(formatted.body).toContain('Vítimas: 4 mortos, 18 feridos');
    expect(formatted.body).toContain('Causa: Velocidade incompatível');
    expect(formatted.body).toContain('Fase crítica: Plena noite');
  });

  it('updates on first notification and respects interval and distance thresholds', () => {
    const now = 1_000_000;
    expect(
      shouldUpdateNearbyNotification({
        previousHotspotId: null,
        previousDistanceM: null,
        previousUpdatedAt: null,
        nextHotspotId: 'hs-1',
        nextDistanceM: 500,
        silencedUntil: null,
        now,
      })
    ).toBe(true);

    // Within min interval -> skip
    expect(
      shouldUpdateNearbyNotification({
        previousHotspotId: 'hs-1',
        previousDistanceM: 500,
        previousUpdatedAt: now,
        nextHotspotId: 'hs-2',
        nextDistanceM: 100,
        silencedUntil: null,
        now: now + MIN_UPDATE_INTERVAL_MS - 1,
      })
    ).toBe(false);

    // Same hotspot, small distance change -> skip
    expect(
      shouldUpdateNearbyNotification({
        previousHotspotId: 'hs-1',
        previousDistanceM: 500,
        previousUpdatedAt: now,
        nextHotspotId: 'hs-1',
        nextDistanceM: 500 + DISTANCE_CHANGE_THRESHOLD_M - 10,
        silencedUntil: null,
        now: now + MIN_UPDATE_INTERVAL_MS,
      })
    ).toBe(false);

    // Same hotspot, distance >= threshold -> update
    expect(
      shouldUpdateNearbyNotification({
        previousHotspotId: 'hs-1',
        previousDistanceM: 500,
        previousUpdatedAt: now,
        nextHotspotId: 'hs-1',
        nextDistanceM: 500 + DISTANCE_CHANGE_THRESHOLD_M,
        silencedUntil: null,
        now: now + MIN_UPDATE_INTERVAL_MS,
      })
    ).toBe(true);

    // Different hotspot after min interval -> update
    expect(
      shouldUpdateNearbyNotification({
        previousHotspotId: 'hs-1',
        previousDistanceM: 500,
        previousUpdatedAt: now,
        nextHotspotId: 'hs-2',
        nextDistanceM: 510,
        silencedUntil: null,
        now: now + MIN_UPDATE_INTERVAL_MS,
      })
    ).toBe(true);
  });

  it('handles 1h silence window', () => {
    const now = 10_000;
    const until = computeSilenceUntil(now);
    expect(until).toBe(now + SILENCE_DURATION_MS);
    expect(isSilenced(until, now + 1000)).toBe(true);
    expect(isSilenced(until, until)).toBe(false);

    expect(
      shouldUpdateNearbyNotification({
        previousHotspotId: null,
        previousDistanceM: null,
        previousUpdatedAt: null,
        nextHotspotId: 'hs-1',
        nextDistanceM: 500,
        silencedUntil: until,
        now: now + 1000,
      })
    ).toBe(false);
  });
});
