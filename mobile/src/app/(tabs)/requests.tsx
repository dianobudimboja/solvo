import { useQuery } from '@tanstack/react-query';
import { router, useFocusEffect } from 'expo-router';
import { Plus } from 'lucide-react-native';
import { useCallback, useState } from 'react';
import { RefreshControl, ScrollView } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { JobCard, RequestCard } from '@/components/cards';
import { Button, Empty, ErrorText, Loading, Segmented, T } from '@/components/ui';
import { api } from '@/lib/api';
import { useBadges } from '@/lib/badges';
import { space, useColors } from '@/lib/theme';
import type { Job, Paginated, ServiceRequest } from '@/lib/types';

export default function Requests() {
  const c = useColors();
  const [tab, setTab] = useState<'requests' | 'jobs'>('jobs');
  const requests = useQuery({ queryKey: ['my-requests'], queryFn: () => api<Paginated<ServiceRequest>>('/requests/') });
  const jobs = useQuery({ queryKey: ['jobs', 'client'], queryFn: () => api<Paginated<Job>>('/jobs/', { query: { role: 'client' } }) });
  const active = tab === 'jobs' ? jobs : requests;
  const waiting = useBadges().data?.requests ?? 0;
  // Ao abrir: actualiza e, se há propostas à espera, mostra logo os pedidos.
  useFocusEffect(
    useCallback(() => {
      requests.refetch();
      jobs.refetch();
      if (waiting > 0) setTab('requests');
      // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [waiting > 0]),
  );

  return (
    <SafeAreaView edges={['top']} style={{ flex: 1, backgroundColor: c.surface }}>
      <ScrollView
        contentContainerStyle={{ padding: space[4], gap: space[4] }}
        refreshControl={<RefreshControl refreshing={active.isRefetching} onRefresh={() => { active.refetch(); }} />}
      >
        <T v="h1">Os teus pedidos</T>
        <Segmented value={tab} onChange={setTab}
          options={[
            { key: 'jobs', label: 'Serviços' },
            { key: 'requests', label: waiting ? `Pedidos publicados · ${waiting}` : 'Pedidos publicados' },
          ]} />
        {active.isLoading ? <Loading /> : <ErrorText error={active.error} />}

        {tab === 'jobs' ? (
          jobs.data?.results.length === 0 ? (
            <Empty title="Ainda não contrataste nenhum serviço" text="Procura um prestador no Início ou publica um pedido." />
          ) : (
            jobs.data?.results.map((j) => <JobCard key={j.id} job={j} />)
          )
        ) : requests.data?.results.length === 0 ? (
          <Empty title="Sem pedidos publicados" text="Diz o que precisas e recebe propostas de quem está perto." />
        ) : (
          requests.data?.results.map((r) => <RequestCard key={r.id} r={r} href={`/request/${r.id}`} />)
        )}
        <Button title="Publicar pedido" icon={Plus} onPress={() => router.push('/request/new')} />
      </ScrollView>
    </SafeAreaView>
  );
}
