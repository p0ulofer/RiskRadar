import Ionicons from '@expo/vector-icons/Ionicons';
import { Tabs } from 'expo-router';
import { StyleSheet, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { useTheme } from '@/theme';

type IconName = keyof typeof Ionicons.glyphMap;

function IconPill({
  focused,
  color,
  name,
}: {
  focused: boolean;
  color: string;
  name: IconName;
}) {
  const { colors } = useTheme();
  return (
    <View style={[styles.iconPill, focused && { backgroundColor: colors.primary }]}>
      <Ionicons name={name} size={20} color={focused ? colors.primaryText : color} />
    </View>
  );
}

export default function TabsLayout() {
  const { colors } = useTheme();
  const insets = useSafeAreaInsets();

  return (
    <Tabs
      screenOptions={{
        headerShown: false,
        tabBarActiveTintColor: colors.primary,
        tabBarInactiveTintColor: colors.textMuted,
        tabBarStyle: {
          backgroundColor: colors.surface,
          borderTopColor: colors.border,
          height: 62 + insets.bottom,
          paddingTop: 8,
          paddingBottom: Math.max(insets.bottom, 8),
        },
        tabBarLabelStyle: styles.label,
        tabBarItemStyle: styles.item,
        sceneStyle: { backgroundColor: colors.background },
      }}
    >
      <Tabs.Screen
        name="index"
        options={{
          title: 'Mapa',
          tabBarIcon: ({ color, focused }) => (
            <IconPill
              focused={focused}
              color={String(color)}
              name={focused ? 'map' : 'map-outline'}
            />
          ),
        }}
      />
      <Tabs.Screen
        name="nearby"
        options={{
          title: 'Perto de mim',
          tabBarIcon: ({ color, focused }) => (
            <IconPill
              focused={focused}
              color={String(color)}
              name={focused ? 'navigate' : 'navigate-outline'}
            />
          ),
        }}
      />
      <Tabs.Screen
        name="settings"
        options={{
          title: 'Configurações',
          tabBarIcon: ({ color, focused }) => (
            <IconPill
              focused={focused}
              color={String(color)}
              name={focused ? 'settings' : 'settings-outline'}
            />
          ),
        }}
      />
    </Tabs>
  );
}

const styles = StyleSheet.create({
  item: {
    paddingHorizontal: 0,
  },
  label: {
    fontSize: 10,
    fontWeight: '700',
    marginTop: 1,
  },
  iconPill: {
    minWidth: 48,
    height: 32,
    borderRadius: 16,
    alignItems: 'center',
    justifyContent: 'center',
  },
});
