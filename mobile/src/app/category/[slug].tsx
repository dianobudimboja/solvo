import { useQuery } from '@tanstack/react-query';
import { router, Stack, useLocalSearchParams } from 'expo-router';
import { useState } from 'react';
import { ScrollView } from 'react-native';

import { AreaPhoto } from '@/components/area';
import { ProviderCard } from '@/components/cards';
import { Button, Chip, Empty, ErrorText, Loading, Row, Screen, Segmented, T } from '@/components/ui';
import { api } from '@/lib/api';
import { useAreaStyle } from '@/lib/categoryStyle';
import { useCurrentLocation } from '@/lib/location';
import { space } from '@/lib/theme';
import type { Category, Paginated, ProviderCard as Provider } from '@/lib/types';

export default function CategoryScreen() {
  const { slug } = useLocalSearchParams<{ slug: string }>();
  const { coords } = useCurrentLocation();
  const [service, setService] = useState<string | null>(null);
  const [order, setOrder] = useState<'distance' | 'rating'>('distance');

  const categories = useQuery({ queryKey: ['categories'], queryFn: () => api<Category[]>('/categories/') });
  const vertical = categories.data?.find((c) => c.slug === slug);
  const areaStyle = useAreaStyle();

  const providers = useQuery({
    queryKey: ['providers', coords, service ?? slug, order],
    enabled: Boolean(coords),
    queryFn: () => api<Paginated<Provider>>('/providers/', {
      query: { ...coords!, category: service ?? slug, order, radius_km: 20 },
    }),
  });

  return (
    <Screen edges={[]}>
      <Stack.Screen options={{ title: vertical?.name ?? '' }} />
      {vertical ? <AreaPhoto area={areaStyle(vertical.slug)} icon={vertical.icon} height={150} title={vertical.name} /> : null}
      <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: space[2] }}>
        <Chip label="Todos" selected={!service} onPress={() => setService(null)} />
        {vertical?.children.map((s) => (
          <Chip key={s.slug} label={s.name} selected={service === s.slug} onPress={() => setService(s.slug)} />
        ))}
      </ScrollView>
      <Segmented
        value={order}
        onChange={setOrder}
        options={[{ key: 'distance', label: 'Mais perto' }, { key: 'rating', label: 'Melhor avaliados' }]}
      />
      {providers.isLoading || !coords ? <Loading /> : <ErrorText error={providers.error} />}
      {providers.data?.results.length === 0 ? (
        <Empty
          title="Ninguém disponível por perto"
          text="Publica o teu pedido e os prestadores que chegarem à tua zona respondem."
          action={<Button title="Publicar pedido" onPress={() => router.push({ pathname: '/request/new', params: { category: service ?? '' } })} />}
        />
      ) : null}
      {providers.data?.results.map((p) => <ProviderCard key={p.id} p={p} />)}
      {providers.data && providers.data.count > 0 ? (
        <Row style={{ justifyContent: 'center' }}>
          <T v="caption" muted>{providers.data.count} prestador(es) num raio de 20 km</T>
        </Row>
      ) : null}
    </Screen>
  );
}
