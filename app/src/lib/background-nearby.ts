import Constants, { ExecutionEnvironment } from 'expo-constants';
import * as Location from 'expo-location';
import { Platform } from 'react-native';

import {
  computeSilenceUntil,
  NEARBY_ACTION_OPEN,
  NEARBY_ACTION_SILENCE,
  NEARBY_NOTIFICATION_CATEGORY,
  NEARBY_NOTIFICATION_ID,
} from '@/lib/nearby-notification';
import {
  dismissPersistentNotification,
  registerNotificationCategory,
  requestNotificationPermission,
  setupNearbyNotificationChannel,
} from '@/lib/notifications';
import {
  INITIAL_NEARBY_TASK_STATE,
  NEARBY_LOCATION_TASK,
  readNearbyTaskState,
  writeNearbyTaskState,
} from '@/tasks/nearby-location-task';

export type BackgroundEnableResult =
  | { ok: true }
  | { ok: false; reason: 'unsupported' | 'notifications_denied' | 'foreground_denied' | 'background_denied' | 'error' };

export function isBackgroundNearbySupported(): boolean {
  if (Platform.OS !== 'android') return false;
  return Constants.executionEnvironment !== ExecutionEnvironment.StoreClient;
}

export async function configureNearbyNotificationActions(): Promise<void> {
  if (!isBackgroundNearbySupported()) return;
  await setupNearbyNotificationChannel();
  await registerNotificationCategory(NEARBY_NOTIFICATION_CATEGORY, [
    {
      identifier: NEARBY_ACTION_OPEN,
      buttonTitle: 'Abrir no mapa',
      options: { opensAppToForeground: true },
    },
    {
      identifier: NEARBY_ACTION_SILENCE,
      buttonTitle: 'Silenciar por 1 h',
      options: { opensAppToForeground: false },
    },
  ]);
}

export async function silenceNearbyNotificationFor1h(): Promise<void> {
  const current = await readNearbyTaskState();
  await writeNearbyTaskState({
    ...current,
    silencedUntil: computeSilenceUntil(Date.now()),
  });
  await dismissPersistentNotification(NEARBY_NOTIFICATION_ID);
}

export async function enableBackgroundNearby(): Promise<BackgroundEnableResult> {
  if (!isBackgroundNearbySupported()) {
    return { ok: false, reason: 'unsupported' };
  }

  try {
    const notifPermission = await requestNotificationPermission();
    if (notifPermission !== 'granted') {
      return { ok: false, reason: 'notifications_denied' };
    }

    const fg = await Location.requestForegroundPermissionsAsync();
    if (fg.status !== 'granted') {
      return { ok: false, reason: 'foreground_denied' };
    }

    const bg = await Location.requestBackgroundPermissionsAsync();
    if (bg.status !== 'granted') {
      return { ok: false, reason: 'background_denied' };
    }

    await configureNearbyNotificationActions();

    const started = await Location.hasStartedLocationUpdatesAsync(NEARBY_LOCATION_TASK);
    if (!started) {
      await Location.startLocationUpdatesAsync(NEARBY_LOCATION_TASK, {
        accuracy: Location.Accuracy.Balanced,
        distanceInterval: 200,
        timeInterval: 30_000,
        foregroundService: {
          notificationTitle: 'RiskRadar ativo',
          notificationBody: 'Monitorando trechos de risco próximos no aparelho.',
          notificationColor: '#0E359D',
        },
      });
    }

    return { ok: true };
  } catch {
    return { ok: false, reason: 'error' };
  }
}

export async function disableBackgroundNearby(): Promise<void> {
  try {
    const started = await Location.hasStartedLocationUpdatesAsync(NEARBY_LOCATION_TASK);
    if (started) {
      await Location.stopLocationUpdatesAsync(NEARBY_LOCATION_TASK);
    }
  } catch {
    // Ignora caso a tarefa não esteja registrada no ambiente atual (ex.: Expo Go).
  }
  await dismissPersistentNotification(NEARBY_NOTIFICATION_ID);
  await writeNearbyTaskState(INITIAL_NEARBY_TASK_STATE);
}
