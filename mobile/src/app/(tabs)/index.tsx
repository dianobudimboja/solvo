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
import { useAreaStyle } from '@/lib/categoryStyle';
import { useCurrentLocation } from '@/lib/location';
import { font, radius, space, type, useColors } from '@/lib/theme';
import type { Category, Paginated, ProviderCard as Provider } from '@/lib/types';

const POPULAR = [
  'manicure-pedicure', 'canalizacao', 'ac-manutencao', 'limpeza-domestica', 'energia-solar', 'websites',
  'apps-moveis', 'electricidade', 'cctv', 'trancas', 'explicacoes', 'mecanico', 'babysitter', 'contabilidade',
];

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
  // Serviços concretos mais pedidos (atalho directo para a lista filtrada).
  const popular = POPULAR.flatMap((slug) => {
    const parent = categories.data?.find((v) => v.children.some((s) => s.slug === slug));
    const service = parent?.children.find((s) => s.slug === slug);
    return parent && service ? [{ parent, service }] : [];
  });
  const totalServices = categories.data?.reduce((n, v) => n + v.children.length, 0) ?? 0;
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
          placeholder="Ex.: manicure, canalizador, website"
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
          <T v="h2">Populares agora</T>
          <ScrollView horizontal showsHorizontalScrollIndicator={false}
            contentContainerStyle={{ gap: space[3], paddingRight: space[4] }} style={{ marginRight: -space[4] }}>
            {popular.map(({ service, parent }) => {
              const area = areaStyle(parent.slug);
              return (
                <Pressable
                  key={service.slug}
                  onPress={() => router.push({ pathname: '/category/[slug]', params: { slug: parent.slug, service: service.slug } })}
                  accessibilityRole="button"
                  accessibilityLabel={service.name}
                  style={({ pressed }) => [{
                    width: 168, padding: space[3], gap: space[3], borderRadius: radius.lg, borderWidth: 1,
                    borderColor: c.line, backgroundColor: c.surface, opacity: pressed ? 0.85 : 1,
                  }]}
                >
                  <View style={{ width: 40, height: 40, borderRadius: radius.md, alignItems: 'center', justifyContent: 'center', backgroundColor: area.bg }}>
                    <CategoryIcon name={area.icon} size={20} color={area.fg} />
                  </View>
                  <View style={{ gap: 2 }}>
                    <T v="label" numberOfLines={2} style={{ fontFamily: font.semibold, minHeight: 40 }}>{service.name}</T>
                    <T v="caption" muted numberOfLines={1}>{parent.name}</T>
                  </View>
                </Pressable>
              );
            })}
          </ScrollView>
        </>
      ) : null}

      <Row style={{ justifyContent: 'space-between', alignItems: 'baseline' }}>
        <T v="h2">Áreas de serviço</T>
        {categories.data ? <T v="caption" muted>{totalServices} serviços</T> : null}
      </Row>
      {categories.isLoading ? <Loading /> : <ErrorText error={categories.error} />}
      <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: space[3] }}>
        {categories.data?.map((cat) => (
          <Pressable
            key={cat.id}
            onPress={() => router.push(`/category/${cat.slug}`)}
            accessibilityRole="button"
            accessibilityLabel={`${cat.name}, ${cat.children.length} serviços`}
            style={({ pressed }) => [{ width: '47%', flexGrow: 1, opacity: pressed ? 0.85 : 1 }]}
          >
            <AreaPhoto area={areaStyle(cat.slug)} icon={cat.icon} title={cat.name} subtitle={`${cat.children.length} serviços`} height={128} />
          </Pressable>
        ))}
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
