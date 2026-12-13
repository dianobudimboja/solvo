import { useQuery, useQueryClient } from '@tanstack/react-query';
import { router } from 'expo-router';
import { Briefcase, ChevronRight, LogOut } from 'lucide-react-native';
import { useState } from 'react';
import { Alert } from 'react-native';

import { PhotoEditor } from '@/components/PhotoEditor';
import { Badge, Button, Card, Field, Row, Screen, T, VerifiedBadge } from '@/components/ui';
import { api } from '@/lib/api';
import { phone } from '@/lib/format';
import { useAuth } from '@/lib/auth';
import { space, useColors } from '@/lib/theme';
import { uploadImage } from '@/lib/media';
import type { MyProviderProfile, User } from '@/lib/types';

export default function Profile() {
  const { user, setUser, updateUser, signOut } = useAuth();
  const queryClient = useQueryClient();
  // A foto aparece noutros ecrãs (cartões, conversas): pede-os de novo.
  const invalidatePhotos = () => {
    queryClient.invalidateQueries({ queryKey: ['providers'] });
    queryClient.invalidateQueries({ queryKey: ['provider'] });
    queryClient.invalidateQueries({ queryKey: ['conversations'] });
  };
  const c = useColors();
  const [editing, setEditing] = useState(false);
  const [name, setName] = useState(user?.name ?? '');
  const provider = useQuery({
    queryKey: ['my-provider'],
    enabled: Boolean(user?.is_provider),
    queryFn: () => api<MyProviderProfile>('/providers/me/'),
  });

  if (!user) return null;

  return (
    <Screen>
      <Row gap={space[4]}>
        <PhotoEditor
          name={user.name}
          uri={user.avatar}
          size={72}
          title="Foto de perfil"
          frontCamera
          onUpload={async (asset) => { setUser(await uploadImage<User>('/me/avatar/', asset)); invalidatePhotos(); }}
          onRemove={async () => { setUser(await api<User>('/me/avatar/', { method: 'DELETE' })); invalidatePhotos(); }}
        />
        <Row style={{ flex: 1, flexDirection: 'column', alignItems: 'flex-start', gap: 2 }}>
          <T v="h1">{user.name}</T>
          <T muted>{user.phone ? phone(user.phone) : user.email}</T>
        </Row>
      </Row>

      {!user.avatar ? (
        <T v="caption" muted>Perfis com foto inspiram mais confiança. Toca na imagem para adicionar a tua.</T>
      ) : null}

      {editing ? (
        <Card>
          <Field label="Nome" value={name} onChangeText={setName} />
          <Row>
            <Button title="Guardar" style={{ flex: 1 }} onPress={async () => { await updateUser({ name: name.trim() }); setEditing(false); }} />
            <Button title="Cancelar" variant="secondary" style={{ flex: 1 }} onPress={() => setEditing(false)} />
          </Row>
        </Card>
      ) : (
        <Button title="Editar nome" variant="secondary" onPress={() => setEditing(true)} />
      )}

      {user.is_provider && provider.data ? (
        <Card onPress={() => router.push('/provider-setup')}>
          <Row style={{ justifyContent: 'space-between' }}>
            <Row>
              <Briefcase size={20} color={c.blue} />
              <T v="h3">{provider.data.display_name}</T>
            </Row>
            <ChevronRight size={18} color={c.inkMuted} />
          </Row>
          {provider.data.is_verified ? (
            <VerifiedBadge />
          ) : (
            <Badge label={provider.data.verification_status === 'rejected' ? 'Verificação recusada' : 'Em verificação'} tone="warning" />
          )}
          <T muted>Perfil de prestador · {provider.data.jobs_completed} serviços concluídos</T>
        </Card>
      ) : !user.is_provider ? (
        <Card style={{ backgroundColor: c.blueSoft, borderColor: c.blueSoft }}>
          <T v="h3">Sabes fazer algum serviço?</T>
          <T muted>Cria o teu perfil de prestador e recebe pedidos de clientes perto de ti. É grátis.</T>
          <Button title="Oferecer serviços" onPress={() => router.push('/provider-setup')} style={{ marginTop: space[2] }} />
        </Card>
      ) : null}

      <Button title="Terminar sessão" icon={LogOut} variant="ghost"
        onPress={() => Alert.alert('Terminar sessão?', '', [
          { text: 'Voltar', style: 'cancel' },
          { text: 'Terminar sessão', style: 'destructive', onPress: signOut },
        ])} />
      <T v="caption" muted style={{ textAlign: 'center' }}>Solvo 0.1</T>
    </Screen>
  );
}
