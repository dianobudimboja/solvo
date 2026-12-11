import * as Location from 'expo-location';
import { useEffect, useState } from 'react';

import type { LatLng } from './types';

// Sem permissão de localização, usamos Talatona (zona de lançamento).
export const FALLBACK: LatLng = { lat: -8.9167, lng: 13.1833 };

export function useCurrentLocation() {
  const [coords, setCoords] = useState<LatLng | null>(null);
  const [denied, setDenied] = useState(false);

  useEffect(() => {
    let alive = true;
    (async () => {
      try {
        const { status } = await Location.requestForegroundPermissionsAsync();
        if (status !== 'granted') {
          if (alive) {
            setDenied(true);
            setCoords(FALLBACK);
          }
          return;
        }
        const pos =
          (await Location.getLastKnownPositionAsync()) ??
          (await Location.getCurrentPositionAsync({ accuracy: Location.Accuracy.Balanced }));
        if (alive) setCoords({ lat: pos.coords.latitude, lng: pos.coords.longitude });
      } catch {
        if (alive) setCoords(FALLBACK);
      }
    })();
    return () => {
      alive = false;
    };
  }, []);

  return { coords, denied };
}
