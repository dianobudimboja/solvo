import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { router, useLocalSearchParams } from 'expo-router';
import { Alert } from 'react-native';

import { ProviderCard } from '@/components/cards';
import { Badge, Button, Card, Empty, ErrorText, Loading, Row, Screen, T } from '@/components/ui';
import { api } from '@/lib/api';
import { kz, proposalStatusLabel, requestStatusLabel, shortDate } from '@/lib/format';
import { space } from '@/lib/theme';
import type { Job, Proposal, ServiceRequest } from '@/lib/types';

export default function RequestDetail() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const qc = useQueryClient();
  const request = useQuery({ queryKey: ['request', id], queryFn: () => api<ServiceRequest>(`/requests/${id}/`) });
  const proposals = useQuery({
    queryKey: ['request-proposals', id],
    queryFn: () => api<Proposal[]>(`/requests/${id}/proposals/`),
    refetchInterval: 15_000, // novas propostas chegam sozinhas
  });

  const refresh = () => {
    qc.invalidateQueries({ queryKey: ['request', id] });
    qc.invalidateQueries({ queryKey: ['request-proposals', id] });
    qc.invalidateQueries({ queryKey: ['my-requests'] });
  };

  const accept = useMutation({
    mutationFn: (p: Proposal) => api<Job>(`/proposals/${p.id}/accept/`, { method: 'POST' }),
    onSuccess: (job) => {
      refresh();
      qc.invalidateQueries({ queryKey: ['jobs'] });
      router.replace(`/job/${job.id}`);
    },
  });
  const reject = useMutation({
    mutationFn: (p: Proposal) => api(`/proposals/${p.id}/reject/`, { method: 'POST' }),
    onSuccess: refresh,
  });
  const cancel = useMutation({
    mutationFn: () => api(`/requests/${id}/cancel/`, { method: 'POST' }),
    onSuccess: refresh,
  });

  if (request.isLoading) return <Loading />;
  const r = request.data;
  if (!r) return <Screen edges={[]}><ErrorText error={request.error} /></Screen>;
  const open = r.status === 'open';

  return (
    <Screen edges={['bottom']}>
      <Row style={{ justifyContent: 'space-between' }}>
        <Badge label={r.category_detail.name} tone="info" />
        <Badge label={requestStatusLabel[r.status]} tone={open ? 'success' : 'neutral'} />
      </Row>
      <T v="h1">{r.title}</T>
      <T>{r.description}</T>
      {r.budget ? <T v="label">Orçamento: {kz(r.budget)}</T> : null}

      <T v="h2">Propostas</T>
      {proposals.isLoading ? <Loading /> : <ErrorText error={proposals.error ?? accept.error ?? reject.error} />}
      {proposals.data?.length === 0 ? (
        <Empty title="Ainda não há propostas" text="Os prestadores perto de ti costumam responder em menos de 1 hora." />
      ) : null}
      {proposals.data?.map((p) => (
        <Card key={p.id} style={{ gap: space[3] }}>
          <Row style={{ justifyContent: 'space-between' }}>
            <T v="h2">{kz(p.price)}</T>
            <Badge label={proposalStatusLabel[p.status]} tone={p.status === 'accepted' ? 'success' : p.status === 'pending' ? 'info' : 'neutral'} />
          </Row>
          {p.available_at ? <T v="label">Disponível: {shortDate(p.available_at)}</T> : null}
          {p.message ? <T muted>“{p.message}”</T> : null}
          <ProviderCard p={p.provider} />
          {open && p.status === 'pending' ? (
            <Row>
              <Button title="Aceitar" style={{ flex: 1 }} loading={accept.isPending && accept.variables?.id === p.id}
                onPress={() => Alert.alert('Aceitar proposta?', `${p.provider.display_name} por ${kz(p.price)}. As outras propostas ficam fechadas.`, [
                  { text: 'Voltar', style: 'cancel' },
                  { text: 'Aceitar', onPress: () => accept.mutate(p) },
                ])} />
              <Button title="Recusar" variant="secondary" style={{ flex: 1 }} onPress={() => reject.mutate(p)} />
            </Row>
          ) : null}
        </Card>
      ))}

      {open ? (
        <Button title="Cancelar pedido" variant="danger" loading={cancel.isPending}
          onPress={() => Alert.alert('Cancelar pedido?', 'Os prestadores deixam de o ver.', [
            { text: 'Voltar', style: 'cancel' },
            { text: 'Cancelar pedido', style: 'destructive', onPress: () => cancel.mutate() },
          ])} />
      ) : null}
    </Screen>
  );
}
