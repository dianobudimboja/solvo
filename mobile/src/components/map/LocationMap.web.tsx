/**
 * Versão web (o react-native-maps não corre no browser): cartão com a
 * localização e ligação para o Google Maps. A app móvel mostra o mapa real.
 */
import { MapPin } from 'lucide-react-native';
import { Pressable, View } from 'react-native';

import { T } from '@/components/ui';
import { openInMaps } from '@/lib/maps';
import { radius, space, useColors } from '@/lib/theme';
import type { LatLng } from '@/lib/types';

type Props = {
  value: LatLng;
  label: string;
  height?: number;
  editable?: boolean;
  onChange?: (value: LatLng) => void;
};

export function LocationMap({ value, label, height = 180 }: Props) {
  const c = useColors();
  return (
    <Pressable
      onPress={() => openInMaps(value.lat, value.lng, label)}
      accessibilityRole="link"
      style={{
        height, borderRadius: radius.lg, borderWidth: 1, borderColor: c.line, backgroundColor: c.surfaceAlt,
        alignItems: 'center', justifyContent: 'center', gap: space[2],
      }}
    >
      <View style={{ width: 44, height: 44, borderRadius: 22, backgroundColor: c.blueSoft, alignItems: 'center', justifyContent: 'center' }}>
        <MapPin size={22} color={c.blue} />
      </View>
      <T v="label">{value.lat.toFixed(5)}, {value.lng.toFixed(5)}</T>
      <T v="caption" color={c.blue}>Abrir no Google Maps</T>
    </Pressable>
  );
}
