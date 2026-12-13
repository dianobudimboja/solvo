import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { router, useLocalSearchParams } from 'expo-router';
import { MessageCircle, Phone } from 'lucide-react-native';
import { useState } from 'react';
import { Alert, Linking, View } from 'react-native';

import { Avatar, Badge, Button, Card, ErrorText, Field, Loading, Row, Screen, StarInput, T } from '@/components/ui';
import { api } from '@/lib/api';
import { jobStatusLabel, jobStatusTone, kz, phone, shortDate } from '@/lib/format';
import { space, useColors } from '@/lib/theme';
import type { Conversation, Job, JobAction, JobStatus, Paginated } from '@/lib/types';

const STEPS: JobStatus[] = ['requested', 'accepted', 'in_progress', 'completed'];
const ACTION_LABEL: Partial<Record<JobAction, string>> = {
  accept: 'Aceitar serviço',
  decline: 'Recusar',
  start: 'Começar serviço',
  complete: 'Marcar como concluído',
};

export default function JobDetail() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const qc = useQueryClient();
  const c = useColors();
  const [rating, setRating] = useState(0);
  const [comment, setComment] = useState('');

  const job = useQuery({ queryKey: ['job', id], queryFn: () => api<Job>(`/jobs/${id}/`), refetchInterval: 20_000 });
  const conversations = useQuery({ queryKey: ['conversations'], queryFn: () => api<Paginated<Conversation>>('/conversations/') });

  const act = useMutation({
    mutationFn: ({ action, body }: { action: JobAction; body?: unknown }) =>
      api<Job>(`/jobs/${id}/${action}/`, { method: 'POST', body }),
    onSuccess: (data) => {
      if (data && 'status' in data) qc.setQueryData(['job', id], data);
      qc.invalidateQueries({ queryKey: ['job', id] });
      qc.invalidateQueries({ queryKey: ['jobs'] });
    },
  });

  if (job.isLoading) return <Loading />;
  const j = job.data;
  if (!j) return <Screen edges={[]}><ErrorText error={job.error} /></Screen>;

  const isClient = j.my_role === 'client';
  const otherName = isClient ? j.provider.display_name : j.client.name || 'Cliente';
  const conversation = conversations.data?.results.find((x) => x.job === j.id);
  const stepIndex = STEPS.indexOf(j.status);
  const primary = j.actions.filter((a) => a in ACTION_LABEL);

  return (
    <Screen edges={['bottom']}>
      <Row style={{ justifyContent: 'space-between' }}>
        <Badge label={jobStatusLabel[j.status]} tone={jobStatusTone[j.status]} />
        {j.price ? <T v="h3">{kz(j.price)}</T> : null}
      </Row>
      <T v="h1">{j.category.name}</T>
      <Row gap={space[3]}>
        <Avatar
          name={otherName}
          uri={isClient ? j.provider.avatar : j.client.avatar}
          size={44}
          rounded={isClient && j.provider.kind === 'company' ? 12 : undefined}
        />
        <View style={{ flex: 1 }}>
          <T v="caption" muted>{isClient ? 'Prestador' : 'Cliente'}</T>
          <T v="h3" numberOfLines={1}>{otherName}</T>
        </View>
      </Row>

      {stepIndex >= 0 ? (
        <Row gap={space[1]}>
          {STEPS.map((s, i) => (
            <View key={s} style={{ flex: 1, gap: 4 }}>
              <View style={{ height: 4, borderRadius: 2, backgroundColor: i <= stepIndex ? c.blue : c.line }} />
              <T v="caption" muted={i > stepIndex}>{jobStatusLabel[s]}</T>
            </View>
          ))}
        </Row>
      ) : null}

      {j.description ? <Card><T>{j.description}</T></Card> : null}
      {j.scheduled_for ? <T v="label">Marcado para {shortDate(j.scheduled_for)}</T> : null}
      {j.address_text ? <T v="label">Zona: {j.address_text}</T> : null}

      {j.contact ? (
        <Card style={{ backgroundColor: c.mintSoft, borderColor: c.mintSoft }}>
          <T v="label">Contacto de {j.contact.name}</T>
          {j.contact.phone ? (
            <>
              <T v="h2">{phone(j.contact.phone)}</T>
              <Button title="Ligar" icon={Phone} variant="secondary" onPress={() => Linking.openURL(`tel:${j.contact!.phone}`)} />
            </>
          ) : (
            <T muted>Ainda não indicou um número. Fala com a pessoa pelas mensagens da app.</T>
          )}
        </Card>
      ) : j.status === 'requested' ? (
        <T v="caption" muted>O contacto fica visível quando o prestador aceitar.</T>
      ) : null}

      {conversation ? (
        <Button title="Abrir conversa" icon={MessageCircle} variant="secondary" onPress={() => router.push(`/chat/${conversation.id}`)} />
      ) : null}

      <ErrorText error={act.error} />
      {primary.map((a) => (
        <Button key={a} title={ACTION_LABEL[a]!} variant={a === 'decline' ? 'secondary' : 'primary'}
          loading={act.isPending && act.variables?.action === a} onPress={() => act.mutate({ action: a })} />
      ))}

      {j.actions.includes('review') ? (
        <Card style={{ gap: space[3] }}>
          <T v="h3">Como correu com {otherName}?</T>
          <StarInput value={rating} onChange={setRating} />
          <Field label="Comentário (opcional)" multiline value={comment} onChangeText={setComment} />
          <Button title="Enviar avaliação" disabled={!rating} loading={act.isPending && act.variables?.action === 'review'}
            onPress={() => act.mutate({ action: 'review', body: { rating, comment } })} />
        </Card>
      ) : null}
      {j.my_review ? <T v="label" color={c.success}>Avaliaste com {j.my_review.rating} estrela(s). Obrigado.</T> : null}

      {j.actions.includes('cancel') ? (
        <Button title="Cancelar serviço" variant="danger"
          onPress={() => Alert.alert('Cancelar serviço?', 'O outro lado é avisado.', [
            { text: 'Voltar', style: 'cancel' },
            { text: 'Cancelar serviço', style: 'destructive', onPress: () => act.mutate({ action: 'cancel', body: { reason: '' } }) },
          ])} />
      ) : null}
    </Screen>
  );
}
