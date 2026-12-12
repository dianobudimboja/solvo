import { useQuery } from '@tanstack/react-query';
import { router, Stack, useLocalSearchParams } from 'expo-router';
import { useState } from 'react';
import { Check } from 'lucide-react-native';
import { Pressable, StyleSheet, View } from 'react-native';

import { AreaPhoto } from '@/components/area';
import { ProviderCard } from '@/components/cards';
import { Button, CategoryIcon, Empty, ErrorText, Loading, Row, Screen, Segmented, T } from '@/components/ui';
import { api } from '@/lib/api';
import { useAreaStyle } from '@/lib/categoryStyle';
import { useCurrentLocation } from '@/lib/location';
import { radius, space, useColors } from '@/lib/theme';
import type { Category, Paginated, ProviderCard as Provider } from '@/lib/types';

export default function CategoryScreen() {
  const { slug, service: initialService } = useLocalSearchParams<{ slug: string; service?: string }>();
  const { coords } = useCurrentLocation();
  const c = useColors();
  const [service, setService] = useState<string | null>(initialService ?? null);
  const [order, setOrder] = useState<'distance' | 'rating'>('distance');

  const categories = useQuery({ queryKey: ['categories'], queryFn: () => api<Category[]>('/categories/') });
  const vertical = categories.data?.find((c) => c.slug === slug);
  const areaStyle = useAreaStyle();
  const area = areaStyle(slug);
  const selectedName = vertical?.children.find((s) => s.slug === service)?.name;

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
      {vertical ? (
        <AreaPhoto area={area} icon={vertical.icon} height={170} title={vertical.name} subtitle={`${vertical.children.length} serviços`} />
      ) : null}

      {vertical ? (
        <View style={{ gap: space[3] }}>
          <Row style={{ justifyContent: 'space-between', alignItems: 'baseline' }}>
            <T v="h3">Escolhe o serviço</T>
            {service ? (
              <Pressable onPress={() => setService(null)} hitSlop={8}>
                <T v="label" color={c.blue}>Ver todos</T>
              </Pressable>
            ) : null}
          </Row>
          <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: space[2] }}>
            {vertical.children.map((s) => {
              const selected = service === s.slug;
              return (
                <Pressable
                  key={s.slug}
                  onPress={() => setService(selected ? null : s.slug)}
                  accessibilityRole="button"
                  accessibilityState={{ selected }}
                  style={({ pressed }) => [styles.service, {
                    borderColor: selected ? area.fg : c.line,
                    backgroundColor: selected ? area.bg : c.surface,
                    opacity: pressed ? 0.85 : 1,
                  }]}
                >
                  <View style={[styles.serviceIcon, { backgroundColor: selected ? area.fg : area.bg }]}>
                    {selected ? <Check size={14} color="#FFFFFF" strokeWidth={2.5} /> : <CategoryIcon name={area.icon} size={14} color={area.fg} />}
                  </View>
                  <T v="label" numberOfLines={3} style={{ flex: 1, color: selected ? area.fg : c.ink }}>{s.name}</T>
                </Pressable>
              );
            })}
          </View>
        </View>
      ) : null}

      <T v="h3">{selectedName ? `Prestadores · ${selectedName}` : 'Prestadores nesta área'}</T>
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

const styles = StyleSheet.create({
  service: {
    width: '48.5%', flexDirection: 'row', alignItems: 'center', gap: space[2],
    minHeight: 52, paddingHorizontal: space[2], paddingVertical: space[2], borderRadius: radius.md, borderWidth: 1,
  },
  serviceIcon: { width: 26, height: 26, borderRadius: 13, alignItems: 'center', justifyContent: 'center' },
});
