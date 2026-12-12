/**
 * Entrada da marca ao abrir a app.
 *
 * O logótipo aparece ao centro sobre navy (continua o ecrã de arranque nativo,
 * que também é navy) e depois:
 *  - `target` definido (ecrã de entrada): voa até à posição final no topo;
 *  - sem `target` (já com sessão): o véu navy desvanece e mostra a app.
 *
 * Corre uma vez por arranque. Com "Reduzir movimento", salta directamente.
 */
import { useEffect, useRef } from 'react';
import { AccessibilityInfo, Animated, Easing, StyleSheet, useWindowDimensions } from 'react-native';

import { SolvoLogo } from './Logo';

export const LOGO_HEIGHT = 34;
const LOGO_WIDTH = (LOGO_HEIGHT * 206) / 56;
const START_SCALE = 1.7;
const NAVY = '#0B1B33';

let played = false;
export const introAlreadyPlayed = () => played;

type Target = { x: number; y: number };

export function BrandIntro({ target, onDone }: { target?: Target | null; onDone: () => void }) {
  const { width, height } = useWindowDimensions();
  const appear = useRef(new Animated.Value(0)).current;
  const travel = useRef(new Animated.Value(0)).current;
  const veil = useRef(new Animated.Value(1)).current;
  const started = useRef(false);
  const done = useRef(onDone);
  done.current = onDone;
  const finish = () => {
    played = true;
    done.current();
  };

  // No ecrã de entrada espera pela posição final do logótipo.
  const ready = target === undefined || target !== null;

  // Corre uma única vez quando estiver pronto; re-renderizações do ecrã por
  // baixo não a interrompem (o callback vive numa ref).
  useEffect(() => {
    if (!ready || started.current) return;
    started.current = true;
    AccessibilityInfo.isReduceMotionEnabled()
      .catch(() => false)
      .then((reduce) => {
        if (reduce) {
          finish();
          return;
        }
        const ease = Easing.bezier(0.2, 0.8, 0.2, 1);
        Animated.sequence([
          Animated.timing(appear, { toValue: 1, duration: 650, easing: Easing.out(Easing.cubic), useNativeDriver: true }),
          Animated.delay(250),
          target
            ? Animated.timing(travel, { toValue: 1, duration: 750, easing: ease, useNativeDriver: true })
            : Animated.timing(veil, { toValue: 0, duration: 420, easing: Easing.in(Easing.quad), useNativeDriver: true }),
        ]).start(finish);
      });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [ready]);

  // Centro do ecrã → centro da posição final.
  const finalX = target ? target.x + LOGO_WIDTH / 2 : width / 2;
  const finalY = target ? target.y + LOGO_HEIGHT / 2 : height / 2;
  const fromX = width / 2 - finalX;
  const fromY = height / 2 - finalY;

  const scale = Animated.multiply(
    appear.interpolate({ inputRange: [0, 1], outputRange: [0.92, 1] }),
    travel.interpolate({ inputRange: [0, 1], outputRange: [START_SCALE, 1] }),
  );

  return (
    <Animated.View
      pointerEvents="none"
      style={[StyleSheet.absoluteFill, { zIndex: 10, opacity: target ? 1 : veil }]}
    >
      {/* Sem target, o fundo navy cobre a app até desvanecer. */}
      {!target ? <Animated.View style={[StyleSheet.absoluteFill, { backgroundColor: NAVY }]} /> : null}
      <Animated.View
        style={{
          position: 'absolute',
          left: finalX - LOGO_WIDTH / 2,
          top: finalY - LOGO_HEIGHT / 2,
          opacity: appear,
          transform: [
            { translateX: travel.interpolate({ inputRange: [0, 1], outputRange: [fromX, 0] }) },
            { translateY: travel.interpolate({ inputRange: [0, 1], outputRange: [fromY, 0] }) },
            { scale },
          ],
        }}
      >
        <SolvoLogo variant="light" height={LOGO_HEIGHT} />
      </Animated.View>
    </Animated.View>
  );
}
