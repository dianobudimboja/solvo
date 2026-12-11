import { Redirect, Stack } from 'expo-router';

import { useAuth } from '@/lib/auth';

export default function AuthLayout() {
  const { user } = useAuth();
  // Já com sessão e nome: não há nada a fazer aqui.
  if (user?.name) return <Redirect href="/" />;
  return <Stack screenOptions={{ headerShown: false }} />;
}
