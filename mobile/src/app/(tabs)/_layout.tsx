import { Redirect, Tabs } from 'expo-router';
import { Briefcase, ClipboardList, House, MessageCircle, User } from 'lucide-react-native';

import { useAuth } from '@/lib/auth';
import { badgeText, useBadges } from '@/lib/badges';
import { font, useColors } from '@/lib/theme';

export default function TabsLayout() {
  const { user } = useAuth();
  const c = useColors();
  const badges = useBadges().data;
  if (!user) return <Redirect href="/login" />;
  if (!user.name) return <Redirect href="/verify" />;

  return (
    <Tabs
      screenOptions={{
        headerShown: false,
        tabBarActiveTintColor: c.blue,
        tabBarInactiveTintColor: c.inkMuted,
        tabBarStyle: { backgroundColor: c.surface, borderTopColor: c.line },
        tabBarLabelStyle: { fontFamily: font.medium, fontSize: 11 },
        tabBarBadgeStyle: { backgroundColor: c.danger, color: '#FFFFFF', fontFamily: font.semibold, fontSize: 11 },
      }}
    >
      <Tabs.Screen name="index" options={{ title: 'Início', tabBarIcon: ({ color }) => <House color={color} size={22} /> }} />
      <Tabs.Screen name="requests" options={{ title: 'Pedidos', tabBarBadge: badgeText(badges?.requests), tabBarIcon: ({ color }) => <ClipboardList color={color} size={22} /> }} />
      <Tabs.Screen
        name="work"
        options={{
          title: 'Trabalho',
          tabBarBadge: badgeText(badges?.work),
          href: user.is_provider ? undefined : null, // só para prestadores
          tabBarIcon: ({ color }) => <Briefcase color={color} size={22} />,
        }}
      />
      <Tabs.Screen name="messages" options={{ title: 'Mensagens', tabBarBadge: badgeText(badges?.messages), tabBarIcon: ({ color }) => <MessageCircle color={color} size={22} /> }} />
      <Tabs.Screen name="profile" options={{ title: 'Perfil', tabBarIcon: ({ color }) => <User color={color} size={22} /> }} />
    </Tabs>
  );
}
