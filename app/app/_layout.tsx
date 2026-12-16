import '@/tasks/nearby-location-task';

import { DarkTheme, DefaultTheme, Stack, ThemeProvider, useRouter } from 'expo-router';
import { StatusBar } from 'expo-status-bar';
import { useEffect } from 'react';
import { useColorScheme } from 'react-native';
import { SafeAreaProvider } from 'react-native-safe-area-context';

import { AlertBanner } from '@/components/AlertBanner';
import {
  configureNearbyNotificationActions,
  silenceNearbyNotificationFor1h,
} from '@/lib/background-nearby';
import { NEARBY_ACTION_SILENCE } from '@/lib/nearby-notification';
import { addNotificationResponseListener } from '@/lib/notifications';
import { AlertsProvider } from '@/store/alerts';
import { DataProvider } from '@/store/data';
import { SettingsProvider } from '@/store/settings';
import { useTheme } from '@/theme';

function RootNavigator() {
  const { colors, isDark } = useTheme();
  const router = useRouter();

  useEffect(() => {
    void configureNearbyNotificationActions();
    const unsubscribe = addNotificationResponseListener((response) => {
      const actionId = response.actionIdentifier;
      if (actionId === NEARBY_ACTION_SILENCE) {
        void silenceNearbyNotificationFor1h();
        return;
      }
      const data = response.notification.request.content.data as
        | { hotspotId?: unknown; url?: unknown }
        | undefined;
      if (typeof data?.hotspotId === 'string' && data.hotspotId.length > 0) {
        router.push(`/hotspot/${data.hotspotId}`);
      }
    });
    return () => {
      unsubscribe?.();
    };
  }, [router]);
  const base = isDark ? DarkTheme : DefaultTheme;
  const navigationTheme = {
    ...base,
    colors: {
      ...base.colors,
      primary: colors.primary,
      background: colors.background,
      card: colors.surface,
      text: colors.text,
      border: colors.border,
      notification: colors.danger,
    },
  };

  return (
    <ThemeProvider value={navigationTheme}>
      <StatusBar style="auto" />
      <Stack
        screenOptions={{
          headerStyle: { backgroundColor: colors.surface },
          headerTintColor: colors.text,
          headerTitleStyle: { fontWeight: '700' },
          contentStyle: { backgroundColor: colors.background },
        }}
      >
        <Stack.Screen name="(tabs)" options={{ headerShown: false }} />
        <Stack.Screen name="hotspot/[id]" options={{ headerShown: false }} />
        <Stack.Screen name="about" options={{ headerShown: false }} />
      </Stack>
      <AlertBanner />
    </ThemeProvider>
  );
}

export default function RootLayout() {
  useColorScheme();
  return (
    <SafeAreaProvider>
      <SettingsProvider>
        <DataProvider>
          <AlertsProvider>
            <RootNavigator />
          </AlertsProvider>
        </DataProvider>
      </SettingsProvider>
    </SafeAreaProvider>
  );
}
