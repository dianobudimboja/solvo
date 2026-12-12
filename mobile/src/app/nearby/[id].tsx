import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useLocalSearchParams } from 'expo-router';
import { useState } from 'react';

import { Avatar, Badge, Button, Card, ErrorText, Field, Loading, Row, Screen, T } from '@/components/ui';
import { api } from '@/lib/api';
import { kz, shortDate } from '@/lib/format';
import { space, useColors } from '@/lib/theme';
import type { Proposal, ServiceRequest } from '@/lib/types';

export default function NearbyRequest() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const qc = useQueryClient();
  const c = useColors();
  const [price, setPrice] = useState('');
  const [message, setMessage] = useState('');

  const request = useQuery({ queryKey: ['nearby', id], queryFn: () => api<ServiceRequest>(`/requests/nearby/${id}/`) });
  const propose = useMutation({
    mutationFn: () => api<Proposal>(`/requests/nearby/${id}/propose/`, {
      body: { price: price.replace(/\D/g, ''), message: message.trim() },
    }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['nearby'] });
    },
  });

  if (request.isLoading) return <Loading />;
  const r = request.data;
  if (!r) return <Screen edges={[]}><ErrorText error={request.error} /></Screen>;
  const sent = r.already_proposed || propose.isSuccess;

  return (
    <Screen edges={['bottom']}>
      <Row style={{ justifyContent: 'space-between' }}>
        <Badge label={r.category_detail.name} tone="info" />
        {r.distance_km != null ? <T v="label">{r.distance_km} km de ti</T> : null}
      </Row>
      <T v="h1">{r.title}</T>
      <T>{r.description}</T>
      <Card>
        <Row gap={space[2]}>
          <Avatar name={r.client.name || 'Cliente'} uri={r.client.avatar} size={32} />
          <T v="label">{r.client.name || 'Cliente'}</T>
        </Row>
        {r.address_text ? <T muted>Zona: {r.address_text}</T> : null}
        {r.desired_date ? <T muted>Quando: {shortDate(r.desired_date)}</T> : null}
        {r.budget ? <T muted>Orçamento: {kz(r.budget)}</T> : null}
        <T muted>{r.proposals_count} proposta(s) até agora</T>
      </Card>

      {sent ? (
        <Card style={{ backgroundColor: c.mintSoft, borderColor: c.mintSoft }}>
          <T v="h3">Proposta enviada</T>
          <T muted>O cliente vê a tua proposta e pode falar contigo em Mensagens.</T>
        </Card>
      ) : (
        <>
          <T v="h2">A tua proposta</T>
          <Field label="Preço (Kz)" keyboardType="number-pad" value={price} onChangeText={setPrice} placeholder="Ex.: 9000" />
          <Field label="Mensagem" multiline value={message} onChangeText={setMessage}
            placeholder="Ex.: Posso hoje às 18h. Levo todo o material." />
          <ErrorText error={propose.error} />
          <Button title="Enviar proposta" onPress={() => propose.mutate()} loading={propose.isPending}
            disabled={!price.replace(/\D/g, '')} style={{ marginTop: space[2] }} />
        </>
      )}
    </Screen>
  );
}
