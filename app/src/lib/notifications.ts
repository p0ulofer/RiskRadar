/**
 * Ponte segura para o expo-notifications.
 *
 * O `index` do pacote `expo-notifications` importa o módulo nativo
 * `ExpoTopicSubscriptionModule` (usado por push com tópicos), que não existe
 * no Expo Go. Importar o pacote inteiro lança
 * `Cannot find native module 'ExpoTopicSubscriptionModule'` e, no dev server,
 * isso vira tela vermelha do LogBox.
 *
 * Por isso carregamos apenas os submódulos que o app usa — permissões,
 * handler de primeiro plano e agendamento — que não tocam o módulo ausente.
 * Se qualquer um deles não estiver disponível, o status vira `unavailable` e o
 * app continua funcionando: banner interno e voz seguem ativos.
 */

import type * as PermissionsModule from 'expo-notifications/build/NotificationPermissions';
import type * as HandlerModule from 'expo-notifications/build/NotificationsHandler';
import type * as SchedulerModule from 'expo-notifications/build/scheduleNotificationAsync';
import type * as DismissModule from 'expo-notifications/build/dismissNotificationAsync';
import type * as CategoryModule from 'expo-notifications/build/setNotificationCategoryAsync';
import type * as ChannelModule from 'expo-notifications/build/setNotificationChannelAsync';
import type * as EmitterModule from 'expo-notifications/build/NotificationsEmitter';
import type { NotificationAction, NotificationResponse } from 'expo-notifications/build/Notifications.types';

export type NotificationPermission = 'granted' | 'denied' | 'undetermined' | 'unavailable';

interface NotificationsApi {
  getPermissionsAsync: typeof PermissionsModule.getPermissionsAsync;
  requestPermissionsAsync: typeof PermissionsModule.requestPermissionsAsync;
  setNotificationHandler: typeof HandlerModule.setNotificationHandler;
  scheduleNotificationAsync: typeof SchedulerModule.scheduleNotificationAsync;
  dismissNotificationAsync: typeof DismissModule.dismissNotificationAsync;
  setNotificationCategoryAsync: typeof CategoryModule.setNotificationCategoryAsync;
  setNotificationChannelAsync: typeof ChannelModule.setNotificationChannelAsync;
  addNotificationResponseReceivedListener: typeof EmitterModule.addNotificationResponseReceivedListener;
}

let cachedApi: NotificationsApi | null | undefined;

function normalize(status: string): NotificationPermission {
  if (status === 'granted') return 'granted';
  if (status === 'denied') return 'denied';
  if (status === 'undetermined') return 'undetermined';
  return 'unavailable';
}

function loadNotifications(): NotificationsApi | null {
  if (cachedApi !== undefined) return cachedApi;
  try {
    // Submódulos: não passam pelo index do pacote (ver comentário do topo).
    // eslint-disable-next-line @typescript-eslint/no-require-imports
    const permissions = require('expo-notifications/build/NotificationPermissions') as
      typeof PermissionsModule;
    // eslint-disable-next-line @typescript-eslint/no-require-imports
    const handler = require('expo-notifications/build/NotificationsHandler') as
      typeof HandlerModule;
    // eslint-disable-next-line @typescript-eslint/no-require-imports
    const scheduler = require('expo-notifications/build/scheduleNotificationAsync') as
      typeof SchedulerModule;
    // eslint-disable-next-line @typescript-eslint/no-require-imports
    const dismiss = require('expo-notifications/build/dismissNotificationAsync') as
      typeof DismissModule;
    // eslint-disable-next-line @typescript-eslint/no-require-imports
    const category = require('expo-notifications/build/setNotificationCategoryAsync') as
      typeof CategoryModule;
    // eslint-disable-next-line @typescript-eslint/no-require-imports
    const channel = require('expo-notifications/build/setNotificationChannelAsync') as
      typeof ChannelModule;
    // eslint-disable-next-line @typescript-eslint/no-require-imports
    const emitter = require('expo-notifications/build/NotificationsEmitter') as
      typeof EmitterModule;

    try {
      handler.setNotificationHandler({
        handleNotification: async () => ({
          shouldShowBanner: true,
          shouldShowList: true,
          shouldPlaySound: false,
          shouldSetBadge: false,
        }),
      });
    } catch {
      // O handler só controla a apresentação em primeiro plano.
    }

    cachedApi = {
      getPermissionsAsync: permissions.getPermissionsAsync,
      requestPermissionsAsync: permissions.requestPermissionsAsync,
      setNotificationHandler: handler.setNotificationHandler,
      scheduleNotificationAsync: scheduler.scheduleNotificationAsync,
      dismissNotificationAsync: dismiss.dismissNotificationAsync,
      setNotificationCategoryAsync: category.setNotificationCategoryAsync,
      setNotificationChannelAsync: channel.setNotificationChannelAsync,
      addNotificationResponseReceivedListener: emitter.addNotificationResponseReceivedListener,
    };
  } catch {
    cachedApi = null;
  }
  return cachedApi;
}

export async function getNotificationPermission(): Promise<NotificationPermission> {
  const api = loadNotifications();
  if (!api) return 'unavailable';
  try {
    const permission = await api.getPermissionsAsync();
    return normalize(permission.status);
  } catch {
    return 'unavailable';
  }
}

export async function requestNotificationPermission(): Promise<NotificationPermission> {
  const api = loadNotifications();
  if (!api) return 'unavailable';
  try {
    let permission = await api.getPermissionsAsync();
    if (!permission.granted) permission = await api.requestPermissionsAsync();
    return normalize(permission.status);
  } catch {
    return 'unavailable';
  }
}

export async function presentLocalNotification(title: string, body: string): Promise<boolean> {
  const api = loadNotifications();
  if (!api) return false;
  try {
    await api.scheduleNotificationAsync({
      content: { title, body, sound: false },
      trigger: null,
    });
    return true;
  } catch {
    return false;
  }
}

export const NEARBY_CHANNEL_ID = 'riskradar-nearby';

export async function setupNearbyNotificationChannel(): Promise<boolean> {
  const api = loadNotifications();
  if (!api) return false;
  try {
    await api.setNotificationChannelAsync(NEARBY_CHANNEL_ID, {
      name: 'Trecho de risco próximo',
      importance: 2, // AndroidImportance.LOW — não vibra nem faz som a cada atualização
      sound: null,
      enableVibrate: false,
      showBadge: false,
    });
    return true;
  } catch {
    return false;
  }
}

export async function registerNotificationCategory(
  categoryId: string,
  actions: NotificationAction[]
): Promise<boolean> {
  const api = loadNotifications();
  if (!api) return false;
  try {
    await api.setNotificationCategoryAsync(categoryId, actions);
    return true;
  } catch {
    return false;
  }
}

export async function presentPersistentNotification(params: {
  identifier: string;
  title: string;
  subtitle?: string;
  body: string;
  categoryIdentifier?: string;
  data?: Record<string, unknown>;
}): Promise<boolean> {
  const api = loadNotifications();
  if (!api) return false;
  try {
    await api.scheduleNotificationAsync({
      identifier: params.identifier,
      content: {
        title: params.title,
        subtitle: params.subtitle,
        body: params.body,
        sound: false,
        sticky: true,
        autoDismiss: false,
        categoryIdentifier: params.categoryIdentifier,
        data: params.data,
      },
      trigger: { channelId: NEARBY_CHANNEL_ID },
    });
    return true;
  } catch {
    return false;
  }
}

export async function dismissPersistentNotification(identifier: string): Promise<boolean> {
  const api = loadNotifications();
  if (!api) return false;
  try {
    await api.dismissNotificationAsync(identifier);
    return true;
  } catch {
    return false;
  }
}

export function addNotificationResponseListener(
  listener: (response: NotificationResponse) => void
): (() => void) | null {
  const api = loadNotifications();
  if (!api) return null;
  try {
    const subscription = api.addNotificationResponseReceivedListener(listener);
    return () => subscription.remove();
  } catch {
    return null;
  }
}
