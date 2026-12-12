/**
 * Escolher e enviar fotos de perfil / logótipos.
 *
 * O telemóvel já recorta (allowsEditing) e comprime; o servidor volta a
 * validar, endireitar, limpar metadados e normalizar para 512×512 — por isso
 * aqui não é preciso tratar a imagem.
 */
import * as ImagePicker from 'expo-image-picker';
import { Platform } from 'react-native';

import { api } from './api';

export type ImageSource = 'library' | 'camera';

export class PermissionDenied extends Error {}

/** Abre a galeria ou a câmara. Devolve null se a pessoa cancelar. */
export async function pickImage(source: ImageSource, opts: { front?: boolean } = {}) {
  const common: ImagePicker.ImagePickerOptions = {
    mediaTypes: 'images',
    allowsEditing: true,
    aspect: [1, 1],
    quality: 0.85,
    // iPhone: pede JPEG em vez de HEIC (o servidor só aceita JPEG/PNG/WebP).
    preferredAssetRepresentationMode: ImagePicker.UIImagePickerPreferredAssetRepresentationMode.Compatible,
  };
  if (source === 'camera') {
    const perm = await ImagePicker.requestCameraPermissionsAsync();
    if (!perm.granted) throw new PermissionDenied('Sem acesso à câmara. Autoriza nas Definições do telemóvel.');
    const res = await ImagePicker.launchCameraAsync({
      ...common,
      cameraType: opts.front ? ImagePicker.CameraType.front : ImagePicker.CameraType.back,
    });
    return res.canceled ? null : res.assets[0];
  }
  const res = await ImagePicker.launchImageLibraryAsync(common);
  return res.canceled ? null : res.assets[0];
}

/** Envia a imagem em multipart (campo `image`) para `path` e devolve a resposta. */
export async function uploadImage<T>(path: string, asset: ImagePicker.ImagePickerAsset): Promise<T> {
  const form = new FormData();
  // Depois do recorte o iOS/Android entrega JPEG; o nome original pode ainda
  // dizer .HEIC, por isso o nome é gerado a partir do tipo real.
  const type = asset.mimeType && asset.mimeType.startsWith('image/') ? asset.mimeType : 'image/jpeg';
  const name = `foto.${type === 'image/png' ? 'png' : type === 'image/webp' ? 'webp' : 'jpg'}`;
  if (Platform.OS === 'web') {
    // No browser o FormData precisa de um Blob verdadeiro.
    const blob = await (await fetch(asset.uri)).blob();
    form.append('image', blob, name);
  } else {
    // No iOS/Android o React Native lê o ficheiro a partir do uri.
    form.append('image', { uri: asset.uri, name, type } as unknown as Blob);
  }
  return api<T>(path, { method: 'PUT', body: form });
}
