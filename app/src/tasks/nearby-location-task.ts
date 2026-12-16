import AsyncStorage from '@react-native-async-storage/async-storage';
import type * as LocationTypes from 'expo-location';
import * as TaskManager from 'expo-task-manager';

import { loadHotspots } from '@/data/repository';
import {
  findNearestHotspot,
  formatNearbyNotification,
  NEARBY_NOTIFICATION_CATEGORY,
  NEARBY_NOTIFICATION_ID,
  shouldUpdateNearbyNotification,
} from '@/lib/nearby-notification';
import { presentPersistentNotification } from '@/lib/notifications';

export const NEARBY_LOCATION_TASK = 'riskradar-nearby-location-task';
export const NEARBY_TASK_STATE_KEY = 'riskradar:nearby-task-state:v1';

export interface NearbyTaskState {
  previousHotspotId: string | null;
  previousDistanceM: number | null;
  previousUpdatedAt: number | null;
  silencedUntil: number | null;
}

export const INITIAL_NEARBY_TASK_STATE: NearbyTaskState = {
  previousHotspotId: null,
  previousDistanceM: null,
  previousUpdatedAt: null,
  silencedUntil: null,
};

export async function readNearbyTaskState(): Promise<NearbyTaskState> {
  try {
    const raw = await AsyncStorage.getItem(NEARBY_TASK_STATE_KEY);
    if (!raw) return INITIAL_NEARBY_TASK_STATE;
    const parsed = JSON.parse(raw) as Partial<NearbyTaskState>;
    return {
      previousHotspotId: parsed.previousHotspotId ?? null,
      previousDistanceM: parsed.previousDistanceM ?? null,
      previousUpdatedAt: parsed.previousUpdatedAt ?? null,
      silencedUntil: parsed.silencedUntil ?? null,
    };
  } catch {
    return INITIAL_NEARBY_TASK_STATE;
  }
}

export async function writeNearbyTaskState(state: NearbyTaskState): Promise<void> {
  try {
    await AsyncStorage.setItem(NEARBY_TASK_STATE_KEY, JSON.stringify(state));
  } catch {
    // Ignora falha de persistência em segundo plano.
  }
}

interface LocationTaskPayload {
  locations?: LocationTypes.LocationObject[];
}

// A tarefa precisa ser registrada no escopo global do módulo (exigência do expo-task-manager).
TaskManager.defineTask<LocationTaskPayload>(NEARBY_LOCATION_TASK, async ({ data, error }) => {
  if (error || !data?.locations?.length) return;

  const latest = data.locations[data.locations.length - 1];
  if (!latest) return;

  const { document } = await loadHotspots();
  const nearest = findNearestHotspot(
    {
      latitude: latest.coords.latitude,
      longitude: latest.coords.longitude,
    },
    document.hotspots
  );
  if (!nearest) return;

  const now = Date.now();
  const state = await readNearbyTaskState();
  const shouldUpdate = shouldUpdateNearbyNotification({
    previousHotspotId: state.previousHotspotId,
    previousDistanceM: state.previousDistanceM,
    previousUpdatedAt: state.previousUpdatedAt,
    nextHotspotId: nearest.hotspot.id,
    nextDistanceM: nearest.distanceM,
    silencedUntil: state.silencedUntil,
    now,
  });

  if (!shouldUpdate) return;

  const formatted = formatNearbyNotification(nearest.hotspot, nearest.distanceM);
  const sent = await presentPersistentNotification({
    identifier: NEARBY_NOTIFICATION_ID,
    title: formatted.title,
    subtitle: formatted.subtitle,
    body: formatted.body,
    categoryIdentifier: NEARBY_NOTIFICATION_CATEGORY,
    data: {
      hotspotId: nearest.hotspot.id,
      url: `/hotspot/${nearest.hotspot.id}`,
    },
  });

  if (sent) {
    await writeNearbyTaskState({
      ...state,
      previousHotspotId: nearest.hotspot.id,
      previousDistanceM: nearest.distanceM,
      previousUpdatedAt: now,
    });
  }
});
