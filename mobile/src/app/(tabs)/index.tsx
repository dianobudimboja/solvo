import { useQuery } from '@tanstack/react-query';
import { router } from 'expo-router';
import { Plus, Search } from 'lucide-react-native';
import { useState } from 'react';
import { Pressable, ScrollView, TextInput, View } from 'react-native';

import { AreaPhoto } from '@/components/area';
import { ProviderCard } from '@/components/cards';
import { Button, Card, CategoryIcon, Empty, ErrorText, Loading, Row, Screen, T } from '@/components/ui';
import { api } from '@/lib/api';
import { useAuth } from '@/lib/auth';
import { AREAS, useAreaStyle } from '@/lib/categoryStyle';
import { useCurrentLocation } from '@/lib/location';
import { radius, space, type, useColors } from '@/lib/theme';
import type { Category, Paginated, ProviderCard as Provider } from '@/lib/types';

export default function Home() {
  const { user } = useAuth();
  const c = useColors();
  const { coords, denied } = useCurrentLocation();
  const [q, setQ] = useState('');
  const [search, setSearch] = useState('');

  const categories = useQuery({ queryKey: ['categories'], queryFn: () => api<Category[]>('/categories/') });
  const providers = useQuery({
    queryKey: ['providers', coords, search],
    enabled: Boolean(coords),
    queryFn: () => api<Paginated<Provider>>('/providers/', { query: { ...coords!, q: search, radius_km: 15 } }),
  });

  const areaStyle = useAreaStyle();
  const popular = categories.data?.filter((c) => AREAS[c.slug]?.photo).slice(0, 8) ?? [];
  const firstName = user?.name.split(' ')[0];

  return (
    <Screen>
      <View style={{ gap: space[1] }}>
        <T v="h1">Olá, {firstName}.</T>
        <T muted>Do que precisas hoje?</T>
      </View>

      <Row style={[{ borderColor: c.lineStrong, borderWidth: 1, borderRadius: radius.md, paddingHorizontal: space[3], minHeight: 48 }]}>
        <Search size={18} color={c.inkMuted} />
        <TextInput
          value={q}
          onChangeText={setQ}
          onSubmitEditing={() => setSearch(q.trim())}
          returnKeyType="search"
          placeholder="Ex.: manicure, canalizador, AC"
          placeholderTextColor={c.inkMuted}
          style={[type.body, { flex: 1, color: c.ink }]}
        />
      </Row>

      <Card style={{ backgroundColor: c.blueSoft, borderColor: c.blueSoft }}>
        <T v="h3">Não sabes quem escolher?</T>
        <T muted>Publica o que precisas e recebe propostas de prestadores perto de ti.</T>
        <Button title="Publicar pedido" icon={Plus} onPress={() => router.push('/request/new')} style={{ marginTop: space[2] }} />
      </Card>

      {popular.length ? (
        <>
          <T v="h2">Mais procurados</T>
          <ScrollView horizontal showsHorizontalScrollIndicator={false}
            contentContainerStyle={{ gap: space[3], paddingRight: space[4] }} style={{ marginRight: -space[4] }}>
            {popular.map((cat) => (
              <Pressable key={cat.id} onPress={() => router.push(`/category/${cat.slug}`)} accessibilityRole="button" accessibilityLabel={cat.name}>
                <AreaPhoto area={areaStyle(cat.slug)} icon={cat.icon} title={cat.name} height={150} style={{ width: 200 }} />
              </Pressable>
            ))}
          </ScrollView>
        </>
      ) : null}

      <T v="h2">Todos os serviços</T>
      {categories.isLoading ? <Loading /> : <ErrorText error={categories.error} />}
      <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: space[3] }}>
        {categories.data?.map((cat) => {
          const area = areaStyle(cat.slug);
          return (
          <Pressable
            key={cat.id}
            onPress={() => router.push(`/category/${cat.slug}`)}
            style={{ width: '30%', flexGrow: 1, alignItems: 'center', gap: space[2], padding: space[3], borderRadius: radius.lg, backgroundColor: area.bg }}
          >
            <CategoryIcon name={cat.icon} size={26} color={area.fg} />
            <T v="caption" style={{ textAlign: 'center', fontSize: 11.5 }} numberOfLines={2} fit>
              {cat.name.replace('Electrodomésticos', 'Electro\u00addomésticos')}
            </T>
          </Pressable>
          );
        })}
      </View>

      <Row style={{ justifyContent: 'space-between' }}>
        <T v="h2">{search ? `Resultados para “${search}”` : 'Perto de ti'}</T>
      </Row>
      {denied ? <T v="caption" muted>Sem acesso à localização: a mostrar Talatona.</T> : null}
      {providers.isLoading || !coords ? <Loading /> : <ErrorText error={providers.error} />}
      {providers.data?.results.length === 0 ? (
        <Empty title="Ainda não há prestadores aqui" text="Publica um pedido: avisamos os prestadores mais próximos." />
      ) : null}
      {providers.data?.results.map((p) => <ProviderCard key={p.id} p={p} />)}
    </Screen>
  );
}
