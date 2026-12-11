import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { router, useLocalSearchParams } from 'expo-router';
import { useState } from 'react';
import { View } from 'react-native';

import { Button, Chip, ErrorText, Field, Loading, Row, Screen, T } from '@/components/ui';
import { api } from '@/lib/api';
import { useCurrentLocation } from '@/lib/location';
import { space } from '@/lib/theme';
import type { Category, ServiceRequest } from '@/lib/types';

export default function NewRequest() {
  const params = useLocalSearchParams<{ category?: string }>();
  const qc = useQueryClient();
  const { coords, denied } = useCurrentLocation();
  const categories = useQuery({ queryKey: ['categories'], queryFn: () => api<Category[]>('/categories/') });

  const initial = params.category || null;
  const [vertical, setVertical] = useState<string | null>(null);
  const [service, setService] = useState<string | null>(initial);
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [budget, setBudget] = useState('');
  const [address, setAddress] = useState('');

  const selectedVertical =
    categories.data?.find((v) => v.slug === vertical) ??
    categories.data?.find((v) => v.children.some((s) => s.slug === service));

  const publish = useMutation({
    mutationFn: () =>
      api<ServiceRequest>('/requests/', {
        body: {
          category: service,
          title: title.trim(),
          description: description.trim(),
          budget: budget ? budget.replace(/\D/g, '') : null,
          address_text: address.trim(),
          location: coords,
        },
      }),
    onSuccess: (r) => {
      qc.invalidateQueries({ queryKey: ['my-requests'] });
      router.replace(`/request/${r.id}`);
    },
  });

  if (categories.isLoading) return <Loading />;
  const ready = Boolean(service && coords) && title.trim().length >= 3 && description.trim().length >= 10;

  return (
    <Screen edges={['bottom']}>
      <View style={{ gap: space[2] }}>
        <T v="label">Área</T>
        <Row style={{ flexWrap: 'wrap' }}>
          {categories.data?.map((v) => (
            <Chip key={v.slug} label={v.name} selected={selectedVertical?.slug === v.slug}
              onPress={() => { setVertical(v.slug); setService(null); }} />
          ))}
        </Row>
      </View>
      {selectedVertical ? (
        <View style={{ gap: space[2] }}>
          <T v="label">Serviço</T>
          <Row style={{ flexWrap: 'wrap' }}>
            {selectedVertical.children.map((s) => (
              <Chip key={s.slug} label={s.name} selected={service === s.slug} onPress={() => setService(s.slug)} />
            ))}
          </Row>
        </View>
      ) : null}
      <Field label="Título" value={title} onChangeText={setTitle} placeholder="Ex.: Manicure com gel hoje" maxLength={120} />
      <Field label="Descrição" multiline value={description} onChangeText={setDescription}
        placeholder="O que precisas, quando, e qualquer detalhe útil." />
      <Field label="Orçamento (opcional)" keyboardType="number-pad" value={budget} onChangeText={setBudget}
        placeholder="Ex.: 10000" hint="Em kwanzas. Ajuda os prestadores a responder com propostas realistas." />
      <Field label="Zona" value={address} onChangeText={setAddress} placeholder="Ex.: Talatona"
        hint={denied ? 'Sem acesso à localização: usamos Talatona como ponto de partida.' : 'Usamos a tua localização actual para encontrar prestadores perto.'} />
      <ErrorText error={publish.error} />
      <Button title="Publicar pedido" onPress={() => publish.mutate()} loading={publish.isPending} disabled={!ready} />
      <T v="caption" muted>Os prestadores perto de ti costumam responder em menos de 1 hora.</T>
    </Screen>
  );
}
