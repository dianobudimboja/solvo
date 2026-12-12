import { useQuery } from '@tanstack/react-query';
import { router, useLocalSearchParams } from 'expo-router';
import { MapPin } from 'lucide-react-native';
import { Pressable, View } from 'react-native';

import { AreaPhoto } from '@/components/area';
import { LocationMap } from '@/components/map/LocationMap';
import { Avatar, Badge, Button, Card, ErrorText, Loading, Rating, Row, Screen, T, VerifiedBadge } from '@/components/ui';
import { api } from '@/lib/api';
import { useAuth } from '@/lib/auth';
import { useAreaStyle } from '@/lib/categoryStyle';
import { openInMaps } from '@/lib/maps';
import { kz, timeAgo } from '@/lib/format';
import { space, useColors } from '@/lib/theme';
import type { Paginated, ProviderDetail, Review } from '@/lib/types';

export default function ProviderScreen() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const { user } = useAuth();
  const c = useColors();
  const provider = useQuery({ queryKey: ['provider', id], queryFn: () => api<ProviderDetail>(`/providers/${id}/`) });
  const reviews = useQuery({ queryKey: ['provider-reviews', id], queryFn: () => api<Paginated<Review>>(`/providers/${id}/reviews/`) });

  const areaStyle = useAreaStyle();

  if (provider.isLoading) return <Loading />;
  if (!provider.data) return <Screen edges={[]}><ErrorText error={provider.error} /></Screen>;
  const p = provider.data;
  const isMe = user?.id === p.user_id;

  return (
    <Screen edges={['bottom']}>
      {(() => {
        // Capa: 1.ª foto do portefólio real; senão, a fotografia da área principal.
        const main = p.categories[0];
        const area = areaStyle(main?.slug);
        const cover = p.photos[0]?.image;
        return <AreaPhoto area={cover ? { ...area, photo: cover } : area} icon={area.icon} height={160} />;
      })()}
      <Row gap={space[4]}>
        <Avatar name={p.display_name} uri={p.avatar} size={64} rounded={p.kind === 'company' ? 16 : undefined} />
        <View style={{ flex: 1, gap: 4 }}>
          <T v="h1">{p.display_name}</T>
          <Row style={{ flexWrap: 'wrap' }}>
            {p.is_verified ? <VerifiedBadge /> : null}
            {p.kind === 'company' ? <Badge label="Empresa" /> : <Badge label="Individual" />}
          </Row>
        </View>
      </Row>

      <Row gap={space[4]} style={{ flexWrap: 'wrap' }}>
        <Rating avg={p.rating_avg} count={p.rating_count} />
        <T v="label">{p.jobs_completed} serviços concluídos</T>
        <Row gap={4}>
          <MapPin size={14} color={c.inkMuted} />
          <T v="caption" muted>{p.address_text || 'Luanda'} · até {p.radius_km} km</T>
        </Row>
      </Row>

      {p.bio ? <T>{p.bio}</T> : null}

      {p.map_location ? (
        <View style={{ gap: space[2] }}>
          <T v="h2">Onde estamos</T>
          <LocationMap value={p.map_location} label={p.display_name} height={170} />
          <Row style={{ justifyContent: 'space-between' }}>
            <T v="caption" muted style={{ flex: 1 }}>{p.address_text || 'Luanda'}</T>
            <Pressable onPress={() => openInMaps(p.map_location!.lat, p.map_location!.lng, p.display_name)} hitSlop={8}>
              <T v="label" color={c.blue}>Abrir no mapa</T>
            </Pressable>
          </Row>
        </View>
      ) : null}

      <T v="h2">Serviços</T>
      {p.offers.length === 0 ? <T muted>{p.categories.map((x) => x.name).join(', ')}</T> : null}
      {p.offers.map((o) => (
        <Card key={o.id}>
          <Row style={{ justifyContent: 'space-between', alignItems: 'flex-start' }}>
            <T v="h3" style={{ flex: 1 }}>{o.title}</T>
            {o.price_from ? <T v="label">desde {kz(o.price_from)}</T> : null}
          </Row>
          {o.description ? <T muted>{o.description}</T> : null}
        </Card>
      ))}

      {!isMe ? (
        <Button title="Contratar" onPress={() => router.push(`/hire/${p.id}`)} />
      ) : (
        <T v="caption" muted>Este é o teu perfil público.</T>
      )}

      <T v="h2">Avaliações</T>
      {reviews.data?.results.length === 0 ? <T muted>Ainda sem avaliações.</T> : null}
      {reviews.data?.results.map((r) => (
        <View key={r.id} style={{ gap: 4, paddingVertical: space[2], borderBottomWidth: 1, borderBottomColor: c.line }}>
          <Row style={{ justifyContent: 'space-between' }}>
            <T v="label">{r.author.name || 'Cliente'} · {'★'.repeat(r.rating)}</T>
            <T v="caption" muted>{timeAgo(r.created_at)}</T>
          </Row>
          {r.comment ? <T muted>{r.comment}</T> : null}
        </View>
      ))}
      <T v="caption" muted>
        O contacto do prestador fica visível depois de ele aceitar o serviço.
      </T>
    </Screen>
  );
}
