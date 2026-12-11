import { useQuery, useQueryClient } from '@tanstack/react-query';
import { router, Stack, useLocalSearchParams } from 'expo-router';
import { Send } from 'lucide-react-native';
import { useEffect, useRef, useState } from 'react';
import { FlatList, KeyboardAvoidingView, Platform, Pressable, TextInput, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { Button, ErrorText, Loading, T } from '@/components/ui';
import { api, wsUrl } from '@/lib/api';
import { useAuth } from '@/lib/auth';
import { shortDate } from '@/lib/format';
import { radius, space, type, useColors } from '@/lib/theme';
import type { Conversation, Message } from '@/lib/types';

export default function Chat() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const { user } = useAuth();
  const c = useColors();
  const qc = useQueryClient();
  const [messages, setMessages] = useState<Message[]>([]);
  const [text, setText] = useState('');
  const [error, setError] = useState<unknown>(null);
  const [sending, setSending] = useState(false);
  const listRef = useRef<FlatList<Message>>(null);
  const messagesRef = useRef(messages);
  messagesRef.current = messages;

  const conversation = useQuery({ queryKey: ['conversation', id], queryFn: () => api<Conversation>(`/conversations/${id}/`) });

  const merge = (incoming: Message[]) =>
    setMessages((prev) => {
      const byId = new Map(prev.map((m) => [m.id, m]));
      incoming.forEach((m) => byId.set(m.id, m));
      return [...byId.values()].sort((a, b) => a.id - b.id);
    });

  // Carga inicial + WebSocket; se o socket cair, vamos buscando com ?after=.
  useEffect(() => {
    let ws: WebSocket | null = null;
    let poll: ReturnType<typeof setInterval> | null = null;
    let alive = true;
    const lastId = () => messagesRef.current.at(-1)?.id;

    api<Message[]>(`/conversations/${id}/messages/`).then((m) => alive && merge(m)).catch(setError);
    qc.invalidateQueries({ queryKey: ['conversations'] });

    const startPolling = () => {
      poll ??= setInterval(async () => {
        const after = lastId();
        try {
          merge(await api<Message[]>(`/conversations/${id}/messages/`, { query: { after } }));
        } catch {
          /* tenta de novo no próximo ciclo */
        }
      }, 5000);
    };
    try {
      ws = new WebSocket(wsUrl(`/ws/chat/${id}/`));
      ws.onmessage = (e) => merge([JSON.parse(e.data) as Message]);
      ws.onerror = startPolling;
      ws.onclose = startPolling;
    } catch {
      startPolling();
    }
    return () => {
      alive = false;
      ws?.close();
      if (poll) clearInterval(poll);
    };
  }, [id, qc]);

  async function send() {
    const body = text.trim();
    if (!body) return;
    setSending(true);
    setError(null);
    try {
      merge([await api<Message>(`/conversations/${id}/messages/`, { body: { body } })]);
      setText('');
    } catch (e) {
      setError(e);
    } finally {
      setSending(false);
    }
  }

  const conv = conversation.data;
  if (conversation.isLoading) return <Loading />;

  return (
    <SafeAreaView edges={['bottom']} style={{ flex: 1, backgroundColor: c.surface }}>
      <Stack.Screen options={{ title: conv?.other.name || 'Conversa' }} />
      <KeyboardAvoidingView style={{ flex: 1 }} behavior={Platform.OS === 'ios' ? 'padding' : undefined} keyboardVerticalOffset={90}>
        {conv?.job ? (
          <View style={{ padding: space[3], borderBottomWidth: 1, borderBottomColor: c.line }}>
            <Button title="Ver serviço" variant="secondary" onPress={() => router.push(`/job/${conv.job}`)} />
          </View>
        ) : null}
        <FlatList
          ref={listRef}
          data={messages}
          keyExtractor={(m) => String(m.id)}
          contentContainerStyle={{ padding: space[4], gap: space[2] }}
          onContentSizeChange={() => listRef.current?.scrollToEnd({ animated: false })}
          renderItem={({ item }) => {
            if (item.kind === 'system') {
              return <T v="caption" muted style={{ textAlign: 'center', marginVertical: space[2] }}>{item.body}</T>;
            }
            const mine = item.sender === user?.id;
            return (
              <View style={{
                alignSelf: mine ? 'flex-end' : 'flex-start', maxWidth: '80%', padding: space[3],
                borderRadius: radius.lg, backgroundColor: mine ? c.blue : c.surfaceAlt,
              }}>
                <T color={mine ? c.onBlue : c.ink}>{item.body}</T>
                <T v="caption" color={mine ? c.onBlue : c.inkMuted} style={{ opacity: 0.8, marginTop: 2 }}>
                  {shortDate(item.created_at)}
                </T>
              </View>
            );
          }}
        />
        <ErrorText error={error} />
        <View style={{ flexDirection: 'row', gap: space[2], padding: space[3], borderTopWidth: 1, borderTopColor: c.line, alignItems: 'flex-end' }}>
          <TextInput
            value={text}
            onChangeText={setText}
            placeholder="Escreve uma mensagem"
            placeholderTextColor={c.inkMuted}
            multiline
            style={[type.body, { flex: 1, color: c.ink, borderWidth: 1, borderColor: c.lineStrong, borderRadius: radius.md, paddingHorizontal: space[3], paddingVertical: space[2], maxHeight: 120 }]}
          />
          <Pressable
            onPress={send}
            disabled={sending || !text.trim()}
            accessibilityLabel="Enviar"
            style={{ width: 48, height: 48, borderRadius: radius.md, backgroundColor: c.blue, alignItems: 'center', justifyContent: 'center', opacity: sending || !text.trim() ? 0.5 : 1 }}
          >
            <Send size={20} color={c.onBlue} />
          </Pressable>
        </View>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}
