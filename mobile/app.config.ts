/**
 * Configuração dinâmica por cima do app.json.
 *
 * Só serve para ler segredos do ambiente (EAS → Environment variables):
 *   GOOGLE_MAPS_ANDROID_API_KEY — mapa nativo no Android (Google Maps SDK).
 * Sem a chave o build funciona na mesma: no Android o mapa é substituído
 * por um cartão com "Abrir no mapa" (ver components/map/LocationMap.tsx).
 */
import type { ConfigContext, ExpoConfig } from 'expo/config';

export default ({ config }: ConfigContext): ExpoConfig => {
  const mapsKey = process.env.GOOGLE_MAPS_ANDROID_API_KEY;
  return {
    ...(config as ExpoConfig),
    plugins: [
      ...(config.plugins ?? []),
      ...(mapsKey ? [['react-native-maps', { androidGoogleMapsApiKey: mapsKey }] as [string, object]] : []),
    ],
    extra: {
      ...config.extra,
      androidMaps: Boolean(mapsKey),
    },
  };
};
