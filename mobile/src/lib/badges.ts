/**
 * Contadores para os pontos vermelhos (separadores e sino).
 *
 * Pergunta ao servidor de 15 em 15 s enquanto a app está aberta e sempre que
 * volta ao primeiro plano. Avisos com a app fechada (push) precisam de um
 * build próprio com expo-notifications — ver README.
 */
import { focusManager, useQuery, useQueryClient } from '@tanstack/react-query';
import { useEffect } from 'react';
import { AppState, Platform } from 'react-native';

import { api } from './api';
import { useAuth } from './auth';

export type Badges = { notifications: number; messages: number; requests: number; work: number };

export function useBadges() {
  const { user } = useAuth();
  return useQuery({
    queryKey: ['badges'],
    enabled: Boolean(user?.name),
    queryFn: () => api<Badges>('/me/badges/'),
    refetchInterval: 15_000,
    staleTime: 5_000,
  });
}

/** Número para tabBarBadge: nada quando é 0, "99+" acima de 99. */
export const badgeText = (n?: number) => (!n ? undefined : n > 99 ? '99+' : n);

/** Marca o separador "Trabalho" como visto (os pedidos novos deixam de contar). */
export function useMarkWorkSeen() {
  const qc = useQueryClient();
  return async () => {
    try {
      qc.setQueryData(['badges'], await api<Badges>('/me/badges/', { body: { tab: 'work' } }));
    } catch {
      // Sem rede: o contador fica como estava; não vale a pena incomodar.
    }
  };
}

/** No telemóvel, o React Query não sabe quando a app volta ao ecrã: ensina-o. */
export function useAppFocusRefetch() {
  useEffect(() => {
    if (Platform.OS === 'web') return;
    const sub = AppState.addEventListener('change', (s) => focusManager.setFocused(s === 'active'));
    return () => sub.remove();
  }, []);
}
