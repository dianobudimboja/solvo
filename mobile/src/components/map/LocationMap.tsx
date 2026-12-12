/**
 * Mapa com um marcador (iOS/Android, react-native-maps; incluído no Expo Go).
 *
 * - Só leitura: mostra onde fica a empresa; tocar abre a app de mapas.
 * - Editável: tocar no mapa ou arrastar o marcador muda o ponto.
 *
 * A versão web está em LocationMap.web.tsx (o react-native-maps não corre
 * no browser).
 */
import { Pressable, StyleSheet, View } from 'react-native';
import MapView, { Marker } from 'react-native-maps';

import type { LatLng } from '@/lib/types';
import { openInMaps } from '@/lib/maps';
import { radius, useColors } from '@/lib/theme';

type Props = {
  value: LatLng;
  label: string;
  height?: number;
  editable?: boolean;
  onChange?: (value: LatLng) => void;
};

// ~1,5 km de lado: vê-se o bairro e as ruas à volta.
const DELTA = { latitudeDelta: 0.012, longitudeDelta: 0.012 };

export function LocationMap({ value, label, height = 180, editable, onChange }: Props) {
  const c = useColors();
  const coordinate = { latitude: value.lat, longitude: value.lng };
  const set = (p: { latitude: number; longitude: number }) => onChange?.({ lat: p.latitude, lng: p.longitude });

  const map = (
    <MapView
      style={StyleSheet.absoluteFill}
      region={{ ...coordinate, ...DELTA }}
      scrollEnabled={editable}
      zoomEnabled={editable}
      rotateEnabled={false}
      pitchEnabled={false}
      toolbarEnabled={false}
      onPress={editable ? (e) => set(e.nativeEvent.coordinate) : undefined}
      pointerEvents={editable ? 'auto' : 'none'}
    >
      <Marker
        coordinate={coordinate}
        title={label}
        pinColor={c.blue}
        draggable={editable}
        onDragEnd={(e) => set(e.nativeEvent.coordinate)}
      />
    </MapView>
  );

  return (
    <View style={[styles.frame, { height, borderColor: c.line }]}>
      {editable ? (
        map
      ) : (
        <Pressable
          style={StyleSheet.absoluteFill}
          onPress={() => openInMaps(value.lat, value.lng, label)}
          accessibilityRole="button"
          accessibilityLabel={`Abrir ${label} na app de mapas`}
        >
          {map}
        </Pressable>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  frame: { borderRadius: radius.lg, overflow: 'hidden', borderWidth: 1 },
});
