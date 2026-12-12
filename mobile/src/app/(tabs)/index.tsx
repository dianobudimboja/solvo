import { keepPreviousData, useQuery } from '@tanstack/react-query';
import { router } from 'expo-router';
import { Bell, ChevronRight, Plus, Search, X } from 'lucide-react-native';
import { useState } from 'react';
import { ActivityIndicator, Keyboard, Pressable, ScrollView, TextInput, View } from 'react-native';

import { AreaPhoto } from '@/components/area';
import { ProviderCard } from '@/components/cards';
import { Button, Card, CategoryIcon, Empty, ErrorText, Loading, Row, Screen, T } from '@/components/ui';
import { api } from '@/lib/api';
import { useAuth } from '@/lib/auth';
import { useBadges } from '@/lib/badges';
import { useAreaStyle } from '@/lib/categoryStyle';
import { useCurrentLocation } from '@/lib/location';
import { matches, searchTerms, useDebounced } from '@/lib/search';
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
  // Pesquisa ao escrever: a partir de 2 letras, 300 ms depois da última tecla.
  const typed = q.trim();
  const searching = typed.length >= 2;
  const debounced = useDebounced(typed, 300);
  const search = searching && debounced.length >= 2 ? debounced : '';
  const pending = searching && debounced !== typed;

  const categories = useQuery({ queryKey: ['categories'], queryFn: () => api<Category[]>('/categories/') });
  const providers = useQuery({
    queryKey: ['providers', coords, search],
    enabled: Boolean(coords),
    queryFn: () => api<Paginated<Provider>>('/providers/', { query: { ...coords!, q: search, radius_km: 15 } }),
    // Mantém os resultados anteriores enquanto chegam os novos (sem "piscar").
    placeholderData: keepPreviousData,
  });

  // Serviços do catálogo que correspondem ao que se escreve (local, imediato).
  const terms = searchTerms(typed);
  const serviceHits = searching
    ? (categories.data ?? []).flatMap((parent) =>
        parent.children
          .filter((s) => matches(`${s.name} ${parent.name}`, terms))
          .map((service) => ({ parent, service })),
      ).slice(0, 6)
    : [];

  const areaStyle = useAreaStyle();
  const unreadNotifications = useBadges().data?.notifications ?? 0;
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
      <Row style={{ justifyContent: 'space-between', alignItems: 'flex-start' }}>
        <View style={{ gap: space[1], flex: 1 }}>
          <T v="h1">Olá, {firstName}.</T>
          <T muted>Do que precisas hoje?</T>
        </View>
        <Pressable
          onPress={() => router.push('/notifications')}
          hitSlop={8}
          accessibilityRole="button"
          accessibilityLabel={unreadNotifications ? `Notificações, ${unreadNotifications} por ler` : 'Notificações'}
          style={({ pressed }) => [{
            width: 44, height: 44, borderRadius: 22, alignItems: 'center', justifyContent: 'center',
            backgroundColor: pressed ? c.surfaceAlt : c.surface, borderWidth: 1, borderColor: c.line,
          }]}
        >
          <Bell size={20} color={c.ink} />
          {unreadNotifications ? (
            <View style={{
              position: 'absolute', top: -4, right: -4, minWidth: 20, height: 20, paddingHorizontal: 5, borderRadius: 10,
              backgroundColor: c.danger, alignItems: 'center', justifyContent: 'center', borderWidth: 2, borderColor: c.surface,
            }}>
              <T style={{ color: '#FFFFFF', fontSize: 11, lineHeight: 14, fontFamily: font.semibold }}>
                {unreadNotifications > 99 ? '99+' : unreadNotifications}
              </T>
            </View>
          ) : null}
        </Pressable>
      </Row>

      <Row style={[{ borderColor: c.lineStrong, borderWidth: 1, borderRadius: radius.md, paddingHorizontal: space[3], minHeight: 48 }]}>
        <Search size={18} color={c.inkMuted} />
        <TextInput
          value={q}
          onChangeText={setQ}
          onSubmitEditing={() => Keyboard.dismiss()}
          returnKeyType="search"
          autoCorrect={false}
          placeholder="Ex.: manicure, canalizador, website"
          placeholderTextColor={c.inkMuted}
          style={[type.body, { flex: 1, color: c.ink }]}
          accessibilityLabel="Pesquisar serviços e prestadores"
        />
        {searching && (pending || providers.isFetching) ? <ActivityIndicator size="small" color={c.blue} /> : null}
        {q ? (
          <Pressable onPress={() => setQ('')} hitSlop={10} accessibilityRole="button" accessibilityLabel="Limpar pesquisa">
            <X size={18} color={c.inkMuted} />
          </Pressable>
        ) : null}
      </Row>

      {searching ? (
        <>
          {serviceHits.length ? (
            <View style={{ gap: space[2] }}>
              <T v="label" muted>Serviços</T>
              {serviceHits.map(({ parent, service }) => {
                const area = areaStyle(parent.slug);
                return (
                  <Pressable
                    key={service.slug}
                    onPress={() => router.push({ pathname: '/category/[slug]', params: { slug: parent.slug, service: service.slug } })}
                    accessibilityRole="button"
                    style={({ pressed }) => [{
                      flexDirection: 'row', alignItems: 'center', gap: space[3], padding: space[3], borderRadius: radius.md,
                      borderWidth: 1, borderColor: c.line, backgroundColor: pressed ? c.surfaceAlt : c.surface,
                    }]}
                  >
                    <View style={{ width: 36, height: 36, borderRadius: radius.md, alignItems: 'center', justifyContent: 'center', backgroundColor: area.bg }}>
                      <CategoryIcon name={area.icon} size={18} color={area.fg} />
                    </View>
                    <View style={{ flex: 1 }}>
                      <T v="label" style={{ fontFamily: font.semibold }} numberOfLines={1}>{service.name}</T>
                      <T v="caption" muted numberOfLines={1}>{parent.name}</T>
                    </View>
                    <ChevronRight size={18} color={c.inkMuted} />
                  </Pressable>
                );
              })}
            </View>
          ) : null}

          <Row style={{ justifyContent: 'space-between', alignItems: 'baseline' }}>
            <T v="label" muted>Prestadores perto de ti</T>
            {search && providers.data && !providers.isPlaceholderData ? (
              <T v="caption" muted>{providers.data.count} {providers.data.count === 1 ? 'encontrado' : 'encontrados'}</T>
            ) : null}
          </Row>
          {!search || (providers.isLoading && !providers.data) ? <Loading /> : <ErrorText error={providers.error} />}
          {search && providers.data?.results.length === 0 && !providers.isPlaceholderData ? (
            <Empty
              title={`Ninguém com “${search}” perto de ti`}
              text="Publica um pedido: avisamos os prestadores mais próximos e recebes propostas."
            />
          ) : null}
          <View style={{ gap: space[3], opacity: providers.isPlaceholderData || pending ? 0.5 : 1 }}>
            {search ? providers.data?.results.map((p) => <ProviderCard key={p.id} p={p} />) : null}
          </View>
          <Button title="Publicar pedido" icon={Plus} variant="secondary" onPress={() => router.push('/request/new')} />
        </>
      ) : (
      <>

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
        <T v="h2">Perto de ti</T>
      </Row>
      {denied ? <T v="caption" muted>Sem acesso à localização: a mostrar Talatona.</T> : null}
      {providers.isLoading || !coords ? <Loading /> : <ErrorText error={providers.error} />}
      {providers.data?.results.length === 0 ? (
        <Empty title="Ainda não há prestadores aqui" text="Publica um pedido: avisamos os prestadores mais próximos." />
      ) : null}
      {providers.data?.results.map((p) => <ProviderCard key={p.id} p={p} />)}
      </>
      )}
    </Screen>
  );
}
