import { router } from 'expo-router';
import { ChevronRight, MapPin } from 'lucide-react-native';
import { View } from 'react-native';

import { jobStatusLabel, jobStatusTone, kz, requestStatusLabel, shortDate, timeAgo } from '@/lib/format';
import { space, useColors } from '@/lib/theme';
import type { Job, ProviderCard as Provider, ServiceRequest } from '@/lib/types';

import { Avatar, Badge, Card, Rating, Row, T, VerifiedBadge } from './ui';

/** O cartão de prestador: tudo o que o cliente precisa para confiar, num só olhar. */
export function ProviderCard({ p }: { p: Provider }) {
  const c = useColors();
  return (
    <Card onPress={() => router.push(`/provider/${p.id}`)}>
      <Row gap={space[3]} style={{ alignItems: 'flex-start' }}>
        <Avatar name={p.display_name} uri={p.avatar} rounded={p.kind === 'company' ? 12 : undefined} />
        <View style={{ flex: 1, gap: 4 }}>
          <Row style={{ justifyContent: 'space-between' }}>
            <T v="h3" numberOfLines={1} style={{ flex: 1 }}>{p.display_name}</T>
            {p.price_from ? <T v="label">desde {kz(p.price_from)}</T> : null}
          </Row>
          <Row style={{ flexWrap: 'wrap' }}>
            {p.is_verified ? <VerifiedBadge /> : null}
            {p.kind === 'company' ? <Badge label="Empresa" /> : null}
          </Row>
          <Row gap={space[3]}>
            <Rating avg={p.rating_avg} count={p.rating_count} />
            <T v="caption" muted>{p.jobs_completed} serviços</T>
          </Row>
          <Row gap={4}>
            <MapPin size={14} color={c.inkMuted} />
            <T v="caption" muted numberOfLines={1}>
              {p.distance_km != null ? `${p.distance_km} km · ` : ''}{p.categories.map((x) => x.name).join(', ')}
            </T>
          </Row>
        </View>
      </Row>
    </Card>
  );
}

export function JobCard({ job }: { job: Job }) {
  const c = useColors();
  const other = job.my_role === 'client' ? job.provider.display_name : job.client.name || 'Cliente';
  return (
    <Card onPress={() => router.push(`/job/${job.id}`)}>
      <Row style={{ justifyContent: 'space-between' }}>
        <Badge label={jobStatusLabel[job.status]} tone={jobStatusTone[job.status]} />
        <T v="caption" muted>{timeAgo(job.created_at)}</T>
      </Row>
      <T v="h3">{job.category.name}</T>
      <Row style={{ justifyContent: 'space-between' }}>
        <T muted>{other}{job.scheduled_for ? ` · ${shortDate(job.scheduled_for)}` : ''}</T>
        <Row gap={4}>
          {job.price ? <T v="label">{kz(job.price)}</T> : null}
          <ChevronRight size={18} color={c.inkMuted} />
        </Row>
      </Row>
    </Card>
  );
}

export function RequestCard({ r, href }: { r: ServiceRequest; href: string }) {
  return (
    <Card onPress={() => router.push(href)}>
      <Row style={{ justifyContent: 'space-between' }}>
        <Badge label={r.category_detail.name} tone="info" />
        <T v="caption" muted>{timeAgo(r.created_at)}</T>
      </Row>
      <T v="h3">{r.title}</T>
      <T muted numberOfLines={2}>{r.description}</T>
      <Row gap={space[3]} style={{ flexWrap: 'wrap' }}>
        {r.distance_km != null ? <T v="caption" muted>{r.distance_km} km</T> : null}
        {r.budget ? <T v="caption" muted>Orçamento {kz(r.budget)}</T> : null}
        <T v="caption" muted>{r.proposals_count} proposta(s)</T>
        {r.already_proposed ? <Badge label="Já respondeste" tone="success" /> : null}
        {r.status !== 'open' ? <Badge label={requestStatusLabel[r.status]} /> : null}
      </Row>
    </Card>
  );
}
