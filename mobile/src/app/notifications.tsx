/**
 * Lista de notificações. Tocar abre o sítio certo (proposta, serviço…) e
 * marca como lida; "Marcar todas como lidas" limpa o sino.
 */
import { useInfiniteQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { router, Stack } from 'expo-router';
import {
  BadgeCheck, Ban, BellRing, CheckCircle2, CircleSlash, ClipboardList, HandCoins, Play, Star, XCircle,
} from 'lucide-react-native';
import { FlatList, Pressable, RefreshControl, View } from 'react-native';

import { Empty, ErrorText, Loading, T } from '@/components/ui';
import { api } from '@/lib/api';
import { timeAgo } from '@/lib/format';
import { radius, space, useColors } from '@/lib/theme';
import type { Paginated } from '@/lib/types';

type Notification = {
  id: number; kind: string; title: string; body: string; link: string; created_at: string; is_read: boolean;
};

const ICON: Record<string, typeof Star> = {
  proposal_received: HandCoins,
  proposal_accepted: CheckCircle2,
  proposal_rejected: CircleSlash,
  job_requested: ClipboardList,
  job_accepted: CheckCircle2,
  job_declined: XCircle,
  job_started: Play,
  job_completed: BadgeCheck,
  job_cancelled: Ban,
  review_received: Star,
  provider_verified: BadgeCheck,
  provider_rejected: XCircle,
};

export default function Notifications() {
  const c = useColors();
  const qc = useQueryClient();
  const list = useInfiniteQuery({
    queryKey: ['notifications'],
    initialPageParam: 1,
    queryFn: ({ pageParam }) => api<Paginated<Notification>>('/notifications/', { query: { page: pageParam } }),
    getNextPageParam: (last, pages) => (last.next ? pages.length + 1 : undefined),
  });
  const items = list.data?.pages.flatMap((p) => p.results) ?? [];
  const unread = items.some((n) => !n.is_read);

  const refresh = () => {
    qc.invalidateQueries({ queryKey: ['notifications'] });
    qc.invalidateQueries({ queryKey: ['badges'] });
  };
  const readAll = useMutation({ mutationFn: () => api('/notifications/read-all/', { method: 'POST' }), onSuccess: refresh });
  const open = async (n: Notification) => {
    if (!n.is_read) api(`/notifications/${n.id}/read/`, { method: 'POST' }).then(refresh).catch(() => {});
    if (n.link) router.push(n.link as never);
  };

  return (
    <>
      <Stack.Screen
        options={{
          headerRight: () =>
            unread ? (
              <Pressable onPress={() => readAll.mutate()} hitSlop={8} accessibilityRole="button">
                <T v="label" color={c.blue}>Marcar todas como lidas</T>
              </Pressable>
            ) : null,
        }}
      />
      {list.isLoading ? <Loading /> : null}
      <FlatList
        data={items}
        keyExtractor={(n) => String(n.id)}
        contentContainerStyle={{ padding: space[4], gap: space[2], flexGrow: 1 }}
        style={{ backgroundColor: c.surface }}
        refreshControl={<RefreshControl refreshing={list.isRefetching} onRefresh={() => { list.refetch(); }} />}
        onEndReached={() => list.hasNextPage && list.fetchNextPage()}
        ListHeaderComponent={<ErrorText error={list.error ?? readAll.error} />}
        ListEmptyComponent={
          list.isLoading ? undefined : (
            <Empty title="Sem notificações" text="Quando receberes propostas, pedidos ou avaliações, aparecem aqui." />
          )
        }
        renderItem={({ item: n }) => {
          const Icon = ICON[n.kind] ?? BellRing;
          return (
            <Pressable
              onPress={() => open(n)}
              accessibilityRole="button"
              accessibilityLabel={`${n.is_read ? '' : 'Não lida. '}${n.title}. ${n.body}`}
              style={({ pressed }) => ({
                flexDirection: 'row', gap: space[3], padding: space[3], borderRadius: radius.lg,
                backgroundColor: pressed ? c.surfaceAlt : n.is_read ? c.surface : c.blueSoft,
                borderWidth: 1, borderColor: n.is_read ? c.line : c.blueSoft,
              })}
            >
              <View style={{
                width: 40, height: 40, borderRadius: 20, alignItems: 'center', justifyContent: 'center',
                backgroundColor: n.is_read ? c.surfaceAlt : c.surface,
              }}>
                <Icon size={20} color={n.is_read ? c.inkMuted : c.blue} />
              </View>
              <View style={{ flex: 1, gap: 2 }}>
                <T v="label" style={{ fontWeight: n.is_read ? '400' : '600' }} numberOfLines={2}>{n.title}</T>
                {n.body ? <T v="caption" muted numberOfLines={2}>{n.body}</T> : null}
                <T v="caption" muted>{timeAgo(n.created_at)}</T>
              </View>
              {!n.is_read ? <View style={{ width: 10, height: 10, borderRadius: 5, backgroundColor: c.blue, marginTop: 4 }} /> : null}
            </Pressable>
          );
        }}
      />
    </>
  );
}
