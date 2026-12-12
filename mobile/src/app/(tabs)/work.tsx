import { useQuery } from '@tanstack/react-query';
import { router, useFocusEffect } from 'expo-router';
import { useCallback, useState } from 'react';
import { RefreshControl, ScrollView } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { JobCard, RequestCard } from '@/components/cards';
import { Button, Card, Empty, ErrorText, Loading, Segmented, T } from '@/components/ui';
import { api } from '@/lib/api';
import { useMarkWorkSeen } from '@/lib/badges';
import { space, useColors } from '@/lib/theme';
import type { Job, MyProviderProfile, Paginated, ServiceRequest } from '@/lib/types';

export default function Work() {
  const c = useColors();
  const [tab, setTab] = useState<'feed' | 'jobs'>('feed');
  const profile = useQuery({ queryKey: ['my-provider'], queryFn: () => api<MyProviderProfile>('/providers/me/') });
  const feed = useQuery({
    queryKey: ['nearby'],
    queryFn: () => api<Paginated<ServiceRequest>>('/requests/nearby/'),
    refetchInterval: 30_000,
  });
  const jobs = useQuery({ queryKey: ['jobs', 'provider'], queryFn: () => api<Paginated<Job>>('/jobs/', { query: { role: 'provider' } }) });
  const active = tab === 'feed' ? feed : jobs;
  const pending = profile.data && !profile.data.is_verified;
  const markSeen = useMarkWorkSeen();
  // Ao abrir o separador, os pedidos novos passam a "vistos" e o feed actualiza.
  useFocusEffect(
    useCallback(() => {
      feed.refetch();
      markSeen();
      // eslint-disable-next-line react-hooks/exhaustive-deps
    }, []),
  );

  return (
    <SafeAreaView edges={['top']} style={{ flex: 1, backgroundColor: c.surface }}>
      <ScrollView
        contentContainerStyle={{ padding: space[4], gap: space[4] }}
        refreshControl={<RefreshControl refreshing={active.isRefetching} onRefresh={() => { active.refetch(); }} />}
      >
        <T v="h1">Trabalho</T>
        {pending ? (
          <Card style={{ backgroundColor: c.surfaceAlt }}>
            <T v="h3">{profile.data?.verification_status === 'rejected' ? 'Verificação recusada' : 'Perfil em verificação'}</T>
            <T muted>
              {profile.data?.verification_status === 'rejected'
                ? 'Envia de novo o BI e uma selfie nítidos para voltares a ser avaliado.'
                : 'A equipa Solvo está a confirmar a tua identidade. Podes ver pedidos, mas só respondes depois de verificado.'}
            </T>
            <Button title="Ver o meu perfil" variant="secondary" onPress={() => router.push('/provider-setup')} />
          </Card>
        ) : null}
        <Segmented value={tab} onChange={setTab}
          options={[{ key: 'feed', label: 'Pedidos perto' }, { key: 'jobs', label: 'Os meus serviços' }]} />
        {active.isLoading ? <Loading /> : <ErrorText error={active.error} />}
        {tab === 'feed' ? (
          feed.data?.results.length === 0 ? (
            <Empty title="Sem pedidos na tua zona agora" text="Puxa para actualizar. Avisamos-te quando houver novos." />
          ) : (
            feed.data?.results.map((r) => <RequestCard key={r.id} r={r} href={`/nearby/${r.id}`} />)
          )
        ) : jobs.data?.results.length === 0 ? (
          <Empty title="Ainda sem serviços" text="Responde a pedidos perto de ti para começares." />
        ) : (
          jobs.data?.results.map((j) => <JobCard key={j.id} job={j} />)
        )}
      </ScrollView>
    </SafeAreaView>
  );
}
