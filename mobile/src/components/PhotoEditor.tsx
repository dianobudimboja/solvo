/**
 * Foto de perfil / logótipo editável: mostra a imagem actual (ou iniciais)
 * com um botão de câmara; ao tocar abre uma folha com as opções.
 *
 * A folha é um Modal próprio (não Alert): funciona igual em iOS, Android e
 * web, e segue a marca.
 */
import type { ImagePickerAsset } from 'expo-image-picker';
import { Camera, Images, Trash2 } from 'lucide-react-native';
import { useState } from 'react';
import { ActivityIndicator, Modal, Pressable, StyleSheet, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { ApiError } from '@/lib/api';
import { ImageSource, pickImage, PermissionDenied } from '@/lib/media';
import { radius, space, useColors } from '@/lib/theme';

import { Avatar, ErrorText, T } from './ui';

type Props = {
  name: string;
  uri: string | null | undefined;
  size?: number;
  /** "logo" mostra cantos arredondados em vez de círculo. */
  shape?: 'circle' | 'logo';
  title: string;
  onUpload: (asset: ImagePickerAsset) => Promise<unknown>;
  onRemove: () => Promise<unknown>;
  frontCamera?: boolean;
};

export function PhotoEditor({ name, uri, size = 72, shape = 'circle', title, onUpload, onRemove, frontCamera }: Props) {
  const c = useColors();
  const insets = useSafeAreaInsets();
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);

  async function run(action: () => Promise<unknown>) {
    setBusy(true);
    setError(null);
    try {
      await action();
    } catch (e) {
      setError(e instanceof PermissionDenied ? new ApiError(0, e.message) : e);
    } finally {
      setBusy(false);
    }
  }

  async function choose(source: ImageSource) {
    setOpen(false);
    // Deixa a folha fechar antes de abrir a câmara/galeria (iOS não abre dois
    // modais ao mesmo tempo).
    await new Promise((r) => setTimeout(r, 350));
    await run(async () => {
      const asset = await pickImage(source, { front: frontCamera });
      if (asset) await onUpload(asset);
    });
  }

  const corner = shape === 'logo' ? radius.lg : size / 2;

  return (
    <View style={{ gap: space[2] }}>
      <Pressable
        onPress={() => setOpen(true)}
        disabled={busy}
        accessibilityRole="button"
        accessibilityLabel={uri ? `Mudar ${title.toLowerCase()}` : `Adicionar ${title.toLowerCase()}`}
        style={{ width: size, height: size }}
      >
        <Avatar name={name} uri={uri} size={size} rounded={corner} />
        <View style={[styles.badge, { backgroundColor: c.blue, borderColor: c.surface }]}>
          {busy ? <ActivityIndicator size="small" color="#FFFFFF" /> : <Camera size={14} color="#FFFFFF" strokeWidth={2.25} />}
        </View>
      </Pressable>
      <ErrorText error={error} />

      <Modal visible={open} transparent animationType="fade" onRequestClose={() => setOpen(false)}>
        <Pressable style={styles.backdrop} onPress={() => setOpen(false)} accessibilityLabel="Fechar" />
        <View style={[styles.sheet, { backgroundColor: c.surface, paddingBottom: Math.max(insets.bottom, space[4]) }]}>
          <View style={[styles.grabber, { backgroundColor: c.line }]} />
          <T v="h3" style={{ marginBottom: space[2] }}>{title}</T>
          <Option icon={Images} label="Escolher da galeria" onPress={() => choose('library')} />
          <Option icon={Camera} label="Tirar fotografia" onPress={() => choose('camera')} />
          {uri ? (
            <Option icon={Trash2} label="Remover" danger onPress={() => { setOpen(false); run(onRemove); }} />
          ) : null}
          <Pressable onPress={() => setOpen(false)} style={styles.cancel} accessibilityRole="button">
            <T v="label" muted>Cancelar</T>
          </Pressable>
        </View>
      </Modal>
    </View>
  );
}

function Option({ icon: Icon, label, onPress, danger }: {
  icon: typeof Camera; label: string; onPress: () => void; danger?: boolean;
}) {
  const c = useColors();
  const color = danger ? c.danger : c.ink;
  return (
    <Pressable
      onPress={onPress}
      accessibilityRole="button"
      style={({ pressed }) => [styles.option, { backgroundColor: pressed ? c.surfaceAlt : 'transparent' }]}
    >
      <Icon size={20} color={color} />
      <T style={{ color }}>{label}</T>
    </Pressable>
  );
}

const styles = StyleSheet.create({
  badge: {
    position: 'absolute', right: -2, bottom: -2, width: 28, height: 28, borderRadius: 14, borderWidth: 2,
    alignItems: 'center', justifyContent: 'center',
  },
  backdrop: { flex: 1, backgroundColor: 'rgba(11,27,51,0.45)' },
  sheet: {
    position: 'absolute', left: 0, right: 0, bottom: 0, paddingHorizontal: space[4], paddingTop: space[3],
    borderTopLeftRadius: 24, borderTopRightRadius: 24, gap: space[1],
  },
  grabber: { alignSelf: 'center', width: 40, height: 4, borderRadius: 2, marginBottom: space[3] },
  option: { flexDirection: 'row', alignItems: 'center', gap: space[3], minHeight: 52, paddingHorizontal: space[2], borderRadius: radius.md },
  cancel: { alignItems: 'center', justifyContent: 'center', minHeight: 48, marginTop: space[1] },
});
