import { Inter_400Regular, Inter_500Medium, Inter_600SemiBold } from '@expo-google-fonts/inter';
import { Manrope_600SemiBold, Manrope_700Bold, Manrope_800ExtraBold } from '@expo-google-fonts/manrope';
import { MutationCache, QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { useFonts } from 'expo-font';
import { SplashScreen, Stack } from 'expo-router';
import { StatusBar } from 'expo-status-bar';
import { useEffect, useState } from 'react';
import { SafeAreaProvider } from 'react-native-safe-area-context';

import { BrandIntro, introAlreadyPlayed } from '@/components/BrandIntro';
import { AuthProvider, useAuth } from '@/lib/auth';
import { useAppFocusRefetch } from '@/lib/badges';
import { font, useColors } from '@/lib/theme';

SplashScreen.preventAutoHideAsync();

// Depois de qualquer acção (aceitar, propor, cancelar…), os contadores mudam.
const queryClient: QueryClient = new QueryClient({
  defaultOptions: { queries: { retry: 1, staleTime: 30_000 } },
  mutationCache: new MutationCache({
    onSettled: () => queryClient.invalidateQueries({ queryKey: ['badges'] }),
  }),
});

function Navigator() {
  const { ready, user } = useAuth();
  useAppFocusRefetch();
  // Com sessão: o logótipo aparece sobre navy e desvanece para a app.
  // Sem sessão, o ecrã de entrada faz a sua própria animação.
  const [veilDone, setVeilDone] = useState(false);
  const c = useColors();
  const [fontsLoaded] = useFonts({
    Manrope_600SemiBold, Manrope_700Bold, Manrope_800ExtraBold,
    Inter_400Regular, Inter_500Medium, Inter_600SemiBold,
  });

  useEffect(() => {
    if (ready && fontsLoaded) SplashScreen.hideAsync();
  }, [ready, fontsLoaded]);

  if (!ready || !fontsLoaded) return null;

  return (
    <>
    <Stack
      screenOptions={{
        headerTintColor: c.ink,
        headerStyle: { backgroundColor: c.surface },
        headerTitleStyle: { fontFamily: font.headingSemi },
        headerShadowVisible: false,
        headerBackTitle: 'Voltar',
        contentStyle: { backgroundColor: c.surface },
      }}
    >
      <Stack.Screen name="(tabs)" options={{ headerShown: false }} />
      <Stack.Screen name="(auth)" options={{ headerShown: false }} />
      <Stack.Screen name="category/[slug]" options={{ title: '' }} />
      <Stack.Screen name="provider/[id]" options={{ title: '' }} />
      <Stack.Screen name="hire/[providerId]" options={{ title: 'Contratar' }} />
      <Stack.Screen name="request/new" options={{ title: 'Publicar pedido' }} />
      <Stack.Screen name="request/[id]" options={{ title: 'O teu pedido' }} />
      <Stack.Screen name="nearby/[id]" options={{ title: 'Pedido' }} />
      <Stack.Screen name="job/[id]" options={{ title: 'Serviço' }} />
      <Stack.Screen name="chat/[id]" options={{ title: 'Conversa' }} />
      <Stack.Screen name="provider-setup" options={{ title: 'Oferecer serviços' }} />
      <Stack.Screen name="notifications" options={{ title: 'Notificações' }} />
    </Stack>
    {!veilDone && user?.name && !introAlreadyPlayed() ? <BrandIntro onDone={() => setVeilDone(true)} /> : null}
    </>
  );
}

export default function RootLayout() {
  return (
    <SafeAreaProvider>
      <QueryClientProvider client={queryClient}>
        <AuthProvider>
          <StatusBar style="dark" />
          <Navigator />
        </AuthProvider>
      </QueryClientProvider>
    </SafeAreaProvider>
  );
}
