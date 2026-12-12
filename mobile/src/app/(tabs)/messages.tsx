import { useQuery, useQueryClient } from '@tanstack/react-query';
import { useCallback } from 'react';
import { router, useFocusEffect } from 'expo-router';
import { RefreshControl, ScrollView, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { Avatar, Card, Empty, ErrorText, Loading, Row, T } from '@/components/ui';
import { api } from '@/lib/api';
import { timeAgo } from '@/lib/format';
import { radius, space, useColors } from '@/lib/theme';
import type { Conversation, Paginated } from '@/lib/types';

export default function Messages() {
  const c = useColors();
  const q = useQuery({
    queryKey: ['conversations'],
    queryFn: () => api<Paginated<Conversation>>('/conversations/'),
    refetchInterval: 20_000,
  });
  const qc = useQueryClient();
  // Ao voltar de uma conversa, as mensagens lidas deixam de contar.
  useFocusEffect(
    useCallback(() => {
      q.refetch();
      qc.invalidateQueries({ queryKey: ['badges'] });
      // eslint-disable-next-line react-hooks/exhaustive-deps
    }, []),
  );

  return (
    <SafeAreaView edges={['top']} style={{ flex: 1, backgroundColor: c.surface }}>
      <ScrollView
        contentContainerStyle={{ padding: space[4], gap: space[3] }}
        refreshControl={<RefreshControl refreshing={q.isRefetching} onRefresh={() => { q.refetch(); }} />}
      >
        <T v="h1">Mensagens</T>
        {q.isLoading ? <Loading /> : <ErrorText error={q.error} />}
        {q.data?.results.length === 0 ? (
          <Empty title="Sem conversas" text="Quando um prestador responder a um pedido teu, a conversa aparece aqui." />
        ) : null}
        {q.data?.results.map((conv) => (
          <Card key={conv.id} onPress={() => router.push(`/chat/${conv.id}`)}>
            <Row gap={space[3]}>
              <Avatar name={conv.other.name || '?'} uri={conv.other.avatar} size={44} />
              <View style={{ flex: 1, gap: 2 }}>
                <Row style={{ justifyContent: 'space-between' }}>
                  <T v="h3" numberOfLines={1} style={{ flex: 1 }}>{conv.other.name || 'Utilizador'}</T>
                  <T v="caption" muted>{timeAgo(conv.last_message_at)}</T>
                </Row>
                {conv.request_title ? <T v="caption" muted numberOfLines={1}>{conv.request_title}</T> : null}
                <Row style={{ justifyContent: 'space-between' }}>
                  <T muted numberOfLines={1} style={{ flex: 1 }}>{conv.last_message?.body ?? ''}</T>
                  {conv.unread > 0 ? (
                    <View style={{ backgroundColor: c.blue, borderRadius: radius.full, minWidth: 20, paddingHorizontal: 6, alignItems: 'center' }}>
                      <T v="caption" color={c.onBlue}>{conv.unread}</T>
                    </View>
                  ) : null}
                </Row>
              </View>
            </Row>
          </Card>
        ))}
      </ScrollView>
    </SafeAreaView>
  );
}
