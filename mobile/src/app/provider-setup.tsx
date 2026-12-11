import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { router } from 'expo-router';
import * as ImagePicker from 'expo-image-picker';
import { useEffect, useState } from 'react';
import { View } from 'react-native';

import { Button, Chip, ErrorText, Field, Loading, Row, Screen, Segmented, T, VerifiedBadge } from '@/components/ui';
import { api } from '@/lib/api';
import { useAuth } from '@/lib/auth';
import { useCurrentLocation } from '@/lib/location';
import { space } from '@/lib/theme';
import type { Category, MyProviderProfile } from '@/lib/types';

const RADII = [5, 10, 15, 25];

export default function ProviderSetup() {
  const { user, refreshUser } = useAuth();
  const qc = useQueryClient();
  const { coords } = useCurrentLocation();
  const categories = useQuery({ queryKey: ['categories'], queryFn: () => api<Category[]>('/categories/') });
  const existing = useQuery({
    queryKey: ['my-provider'],
    enabled: Boolean(user?.is_provider),
    queryFn: () => api<MyProviderProfile>('/providers/me/'),
  });

  const [kind, setKind] = useState<'individual' | 'company'>('individual');
  const [name, setName] = useState(user?.name ?? '');
  const [bio, setBio] = useState('');
  const [selected, setSelected] = useState<string[]>([]);
  const [area, setArea] = useState('');
  const [radiusKm, setRadiusKm] = useState(10);
  const [open, setOpen] = useState<string | null>(null);

  useEffect(() => {
    const p = existing.data;
    if (!p) return;
    setKind(p.kind);
    setName(p.display_name);
    setBio(p.bio);
    setSelected(p.categories);
    setArea(p.address_text);
    setRadiusKm(p.radius_km);
  }, [existing.data]);

  const save = useMutation({
    mutationFn: () => {
      const body = {
        kind, display_name: name.trim(), bio: bio.trim(), categories: selected,
        address_text: area.trim(), radius_km: radiusKm,
        ...(existing.data ? {} : { location: coords }),
      };
      return existing.data
        ? api<MyProviderProfile>('/providers/me/', { method: 'PATCH', body })
        : api<MyProviderProfile>('/providers/me/', { method: 'POST', body });
    },
    onSuccess: async () => {
      await refreshUser();
      qc.invalidateQueries({ queryKey: ['my-provider'] });
      router.replace('/work');
    },
  });

  if (categories.isLoading || existing.isLoading) return <Loading />;
  const toggle = (slug: string) =>
    setSelected((s) => (s.includes(slug) ? s.filter((x) => x !== slug) : s.length < 10 ? [...s, slug] : s));
  const ready = name.trim().length >= 2 && selected.length > 0 && (existing.data || coords);

  return (
    <Screen edges={['bottom']}>
      {existing.data?.is_verified ? <VerifiedBadge /> : null}
      {!existing.data ? (
        <T muted>Cria o teu perfil em 1 minuto. Depois, a equipa Solvo verifica a tua identidade (BI e selfie) antes de começares a responder a pedidos.</T>
      ) : null}
      <Segmented value={kind} onChange={setKind}
        options={[{ key: 'individual', label: 'Trabalho por conta própria' }, { key: 'company', label: 'Empresa' }]} />
      <Field label={kind === 'company' ? 'Nome da empresa' : 'Nome público'} value={name} onChangeText={setName} />
      <Field label="Sobre ti" multiline value={bio} onChangeText={setBio}
        placeholder="Ex.: 8 anos de experiência em unhas de gel. Levo todo o material." />

      <View style={{ gap: space[2] }}>
        <T v="label">Que serviços fazes? ({selected.length}/10)</T>
        {categories.data?.map((v) => (
          <View key={v.slug} style={{ gap: space[2] }}>
            <Chip label={`${v.name}${v.children.some((s) => selected.includes(s.slug)) ? ' ✓' : ''}`}
              selected={open === v.slug} onPress={() => setOpen(open === v.slug ? null : v.slug)} />
            {open === v.slug ? (
              <Row style={{ flexWrap: 'wrap', paddingLeft: space[3] }}>
                {v.children.map((s) => (
                  <Chip key={s.slug} label={s.name} selected={selected.includes(s.slug)} onPress={() => toggle(s.slug)} />
                ))}
              </Row>
            ) : null}
          </View>
        ))}
      </View>

      <Field label="Zona onde trabalhas" value={area} onChangeText={setArea} placeholder="Ex.: Talatona, Luanda"
        hint={existing.data ? undefined : 'O ponto de partida é a tua localização actual.'} />
      <View style={{ gap: space[2] }}>
        <T v="label">Até que distância te deslocas?</T>
        <Row>{RADII.map((r) => <Chip key={r} label={`${r} km`} selected={radiusKm === r} onPress={() => setRadiusKm(r)} />)}</Row>
      </View>

      <ErrorText error={save.error} />
      <Button title={existing.data ? 'Guardar alterações' : 'Criar perfil de prestador'}
        onPress={() => save.mutate()} loading={save.isPending} disabled={!ready} />
      {existing.data && !existing.data.is_verified ? <VerificationUpload onDone={() => qc.invalidateQueries({ queryKey: ['my-provider'] })} /> : null}
    </Screen>
  );
}

/** Envio do BI (galeria ou câmara) e de uma selfie para a verificação manual. */
function VerificationUpload({ onDone }: { onDone: () => void }) {
  const [bi, setBi] = useState<ImagePicker.ImagePickerAsset | null>(null);
  const [selfie, setSelfie] = useState<ImagePicker.ImagePickerAsset | null>(null);
  const upload = useMutation({
    mutationFn: () => {
      const form = new FormData();
      const part = (a: ImagePicker.ImagePickerAsset, name: string) =>
        ({ uri: a.uri, name: `${name}.jpg`, type: a.mimeType ?? 'image/jpeg' }) as unknown as Blob;
      form.append('id_document', part(bi!, 'bi'));
      form.append('selfie', part(selfie!, 'selfie'));
      return api<MyProviderProfile>('/providers/me/', { method: 'PATCH', body: form });
    },
    onSuccess: onDone,
  });

  async function pickBi() {
    const res = await ImagePicker.launchImageLibraryAsync({ mediaTypes: 'images', quality: 0.7 });
    if (!res.canceled) setBi(res.assets[0]);
  }
  async function takeSelfie() {
    const perm = await ImagePicker.requestCameraPermissionsAsync();
    if (!perm.granted) return;
    const res = await ImagePicker.launchCameraAsync({
      mediaTypes: 'images', quality: 0.7, cameraType: ImagePicker.CameraType.front,
    });
    if (!res.canceled) setSelfie(res.assets[0]);
  }

  return (
    <View style={{ gap: space[2] }}>
      <T v="h3">Verificação de identidade</T>
      <T muted>Envia uma foto do teu BI e uma selfie. Só a equipa Solvo vê estes documentos.</T>
      <Button title={bi ? 'BI escolhido ✓' : 'Escolher foto do BI'} variant="secondary" onPress={pickBi} />
      <Button title={selfie ? 'Selfie tirada ✓' : 'Tirar selfie'} variant="secondary" onPress={takeSelfie} />
      <ErrorText error={upload.error} />
      {upload.isSuccess ? (
        <T v="label">Documentos enviados. Avisamos-te quando estiveres verificado.</T>
      ) : (
        <Button title="Enviar para verificação" disabled={!bi || !selfie} loading={upload.isPending} onPress={() => upload.mutate()} />
      )}
    </View>
  );
}
