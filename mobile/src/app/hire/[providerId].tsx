import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { router, useLocalSearchParams } from 'expo-router';
import { useState } from 'react';
import { View } from 'react-native';

import { Button, Card, Chip, ErrorText, Field, Loading, Row, Screen, T } from '@/components/ui';
import { api } from '@/lib/api';
import { kz } from '@/lib/format';
import { useCurrentLocation } from '@/lib/location';
import { space } from '@/lib/theme';
import type { Category, Job, ProviderDetail } from '@/lib/types';

export default function Hire() {
  const { providerId } = useLocalSearchParams<{ providerId: string }>();
  const qc = useQueryClient();
  const { coords } = useCurrentLocation();
  const provider = useQuery({ queryKey: ['provider', providerId], queryFn: () => api<ProviderDetail>(`/providers/${providerId}/`) });
  const categories = useQuery({ queryKey: ['categories'], queryFn: () => api<Category[]>('/categories/') });

  const [offerId, setOfferId] = useState<number | null>(null);
  const [service, setService] = useState<string | null>(null);
  const [description, setDescription] = useState('');
  const [address, setAddress] = useState('');
  const [when, setWhen] = useState('');

  const p = provider.data;
  // Serviços possíveis: os do perfil; se o perfil tem uma vertical, todos os filhos dela.
  const services = (p?.categories ?? []).flatMap((cat) => {
    const vertical = categories.data?.find((v) => v.slug === cat.slug);
    return vertical ? vertical.children : [cat];
  });

  const hire = useMutation({
    mutationFn: () => {
      const offer = p?.offers.find((o) => o.id === offerId);
      return api<Job>('/jobs/', {
        body: {
          provider: p!.id,
          category: offer?.category ?? service,
          offer: offerId,
          description: [description, when && `Quando: ${when}`].filter(Boolean).join('\n'),
          address_text: address,
          location: coords,
        },
      });
    },
    onSuccess: (job) => {
      qc.invalidateQueries({ queryKey: ['jobs'] });
      router.replace(`/job/${job.id}`);
    },
  });

  if (!p) return <Loading />;
  const ready = Boolean(offerId || service) && description.trim().length >= 5;

  return (
    <Screen edges={['bottom']}>
      <T v="h2">{p.display_name}</T>
      {p.offers.length > 0 ? (
        <View style={{ gap: space[2] }}>
          <T v="label">Escolhe o serviço</T>
          {p.offers.map((o) => (
            <Card key={o.id} onPress={() => { setOfferId(o.id); setService(null); }}
              style={offerId === o.id ? { borderWidth: 2 } : undefined}>
              <Row style={{ justifyContent: 'space-between' }}>
                <T v="h3" style={{ flex: 1 }}>{o.title}</T>
                {o.price_from ? <T v="label">desde {kz(o.price_from)}</T> : null}
              </Row>
            </Card>
          ))}
        </View>
      ) : null}
      <View style={{ gap: space[2] }}>
        <T v="label">{p.offers.length ? 'Ou outro serviço' : 'Escolhe o serviço'}</T>
        <Row style={{ flexWrap: 'wrap' }}>
          {services.map((s) => (
            <Chip key={s.slug} label={s.name} selected={service === s.slug}
              onPress={() => { setService(s.slug); setOfferId(null); }} />
          ))}
        </Row>
      </View>
      <Field label="O que precisas" multiline value={description} onChangeText={setDescription}
        placeholder="Ex.: manicure com gel, para 2 pessoas." />
      <Field label="Quando" value={when} onChangeText={setWhen} placeholder="Ex.: hoje às 18h" />
      <Field label="Zona ou morada" value={address} onChangeText={setAddress} placeholder="Ex.: Talatona, Condomínio X"
        hint="A morada exacta só é partilhada depois do aceite." />
      <ErrorText error={hire.error} />
      <Button title="Enviar pedido ao prestador" onPress={() => hire.mutate()} loading={hire.isPending} disabled={!ready} />
      <T v="caption" muted>O prestador confirma ou recusa. Só pagas a quem aceitar o serviço.</T>
    </Screen>
  );
}
