/**
 * Animação de fundo do ecrã de entrada: conta, em 6 segundos, o que o Solvo faz.
 *
 *   1. Alguém pede um serviço (balão sobre o ponto azul, com ondas de procura).
 *   2. Prestadores por perto acendem-se e ligam-se ao pedido.
 *   3. Um deles fica verde (mint) — o encontro — com o cartão do prestador.
 *
 * Repete com outro cenário (beleza, canalização, ar condicionado...).
 * Tudo com Animated + useNativeDriver (opacity/transform), por isso corre a
 * 60 fps também em telemóveis modestos. Com "Reduzir movimento" activo no
 * sistema, mostra um quadro parado do momento do encontro.
 */
import { useEffect, useMemo, useRef, useState } from 'react';
import { AccessibilityInfo, Animated, Easing, LayoutChangeEvent, StyleSheet, Text, View } from 'react-native';
import Svg, { Circle, Defs, Line, Path, RadialGradient, Stop } from 'react-native-svg';

import { AREAS } from '@/lib/categoryStyle';
import { font } from '@/lib/theme';

import { CategoryIcon } from './ui';

const BLUE = '#2457F5';
const MINT = '#19C2A0';
const CYCLE = 6000;

type P = [number, number]; // posição relativa (0–1)

const SCENARIOS: {
  area: keyof typeof AREAS; ask: string; who: string; detail: string; providers: P[]; chosen: number;
}[] = [
  { area: 'beleza', ask: 'Preciso de manicure em casa', who: 'Joana Nails', detail: 'Talatona · 1,2 km · ★ 4,8', providers: [[0.2, 0.33], [0.79, 0.35], [0.27, 0.72], [0.83, 0.68]], chosen: 1 },
  { area: 'reparacoes', ask: 'A torneira da cozinha está a pingar', who: 'Kiala Canalizações', detail: 'Morro Bento · 0,6 km · ★ 4,8', providers: [[0.16, 0.42], [0.74, 0.3], [0.22, 0.7], [0.8, 0.72]], chosen: 2 },
  { area: 'ar-condicionado', ask: 'O AC não arrefece', who: 'Frio Total', detail: 'Benfica · 2,1 km · ★ 4,7', providers: [[0.25, 0.3], [0.82, 0.44], [0.15, 0.62], [0.7, 0.74]], chosen: 1 },
  { area: 'limpeza', ask: 'Limpeza geral ao apartamento', who: 'Brilho Casa', detail: 'Camama · 1,8 km · ★ 4,6', providers: [[0.18, 0.36], [0.8, 0.32], [0.3, 0.74], [0.84, 0.62]], chosen: 3 },
];

/** Pontos de fundo: a cidade cheia de prestadores. */
const CITY: P[] = [
  [0.08, 0.24], [0.36, 0.22], [0.62, 0.2], [0.92, 0.26], [0.1, 0.55], [0.42, 0.4], [0.6, 0.62],
  [0.93, 0.52], [0.06, 0.82], [0.45, 0.84], [0.66, 0.88], [0.95, 0.86], [0.36, 0.58], [0.57, 0.36],
];

const PIN: P = [0.5, 0.55];

export function MatchAnimation() {
  const [size, setSize] = useState({ w: 0, h: 0 });
  const [index, setIndex] = useState(0);
  const [reduce, setReduce] = useState(false);
  const t = useRef(new Animated.Value(0)).current;
  const ripple = useRef(new Animated.Value(0)).current;
  const twinkle = useRef(new Animated.Value(0)).current;

  useEffect(() => {
    AccessibilityInfo.isReduceMotionEnabled().then(setReduce).catch(() => {});
    const sub = AccessibilityInfo.addEventListener('reduceMotionChanged', setReduce);
    return () => sub.remove();
  }, []);

  // Linha de tempo de cada cenário; no fim passa ao seguinte.
  useEffect(() => {
    if (reduce) {
      t.setValue(0.62);
      return;
    }
    t.setValue(0);
    const anim = Animated.timing(t, { toValue: 1, duration: CYCLE, easing: Easing.linear, useNativeDriver: true });
    anim.start(({ finished }) => finished && setIndex((i) => (i + 1) % SCENARIOS.length));
    return () => anim.stop();
  }, [index, reduce, t]);

  // Ondas de procura e cintilar da cidade: contínuos.
  useEffect(() => {
    if (reduce) return;
    const loops = [
      Animated.loop(Animated.timing(ripple, { toValue: 1, duration: 2400, easing: Easing.out(Easing.quad), useNativeDriver: true })),
      Animated.loop(Animated.sequence([
        Animated.timing(twinkle, { toValue: 1, duration: 1800, easing: Easing.inOut(Easing.sin), useNativeDriver: true }),
        Animated.timing(twinkle, { toValue: 0, duration: 1800, easing: Easing.inOut(Easing.sin), useNativeDriver: true }),
      ])),
    ];
    loops.forEach((l) => l.start());
    return () => loops.forEach((l) => l.stop());
  }, [reduce, ripple, twinkle]);

  const onLayout = (e: LayoutChangeEvent) => setSize({ w: e.nativeEvent.layout.width, h: e.nativeEvent.layout.height });
  const s = SCENARIOS[index];
  const area = AREAS[s.area];
  const { w, h } = size;
  const at = ([x, y]: P) => ({ x: x * w, y: y * h });
  const pin = at(PIN);

  // Fases (fracção do ciclo).
  const fade = (a: number, b: number, c: number, d: number) =>
    t.interpolate({ inputRange: [0, a, b, c, d, 1], outputRange: [0, 0, 1, 1, 0, 0], extrapolate: 'clamp' });
  const ask = fade(0.02, 0.1, 0.42, 0.5);
  const lines = s.providers.map((_, i) => fade(0.2 + i * 0.06, 0.28 + i * 0.06, 0.8, 0.9));
  const match = fade(0.46, 0.54, 0.82, 0.92);
  const matchScale = t.interpolate({ inputRange: [0, 0.46, 0.54, 0.6, 1], outputRange: [0.6, 0.6, 1.15, 1, 1], extrapolate: 'clamp' });
  const step = (i: number) => {
    const ranges = [[0, 0.2], [0.2, 0.46], [0.46, 0.92]][i];
    return t.interpolate({
      inputRange: [0, Math.max(ranges[0] - 0.001, 0), ranges[0] + 0.04, ranges[1] - 0.02, ranges[1] + 0.02, 1],
      outputRange: [i === 0 ? 1 : 0.35, i === 0 ? 1 : 0.35, 1, 1, 0.35, 0.35],
      extrapolate: 'clamp',
    });
  };

  const chosen = at(s.providers[s.chosen]);
  const cardW = Math.min(220, w * 0.62);
  const cardX = Math.min(Math.max(chosen.x - cardW / 2, 16), w - cardW - 16);
  const cardBelow = chosen.y < h * 0.5;
  const cardY = cardBelow ? chosen.y + 18 : chosen.y - 82;

  const roads = useMemo(() => {
    if (!w) return null;
    // Avenidas suaves e quarteirões: um mapa abstracto, não um mapa real.
    return (
      <>
        <Path d={`M0 ${h * 0.3} C ${w * 0.3} ${h * 0.24}, ${w * 0.55} ${h * 0.4}, ${w} ${h * 0.34}`} stroke="#FFFFFF" strokeOpacity={0.09} strokeWidth={10} fill="none" />
        <Path d={`M${w * 0.12} 0 C ${w * 0.2} ${h * 0.4}, ${w * 0.05} ${h * 0.7}, ${w * 0.18} ${h}`} stroke="#FFFFFF" strokeOpacity={0.07} strokeWidth={8} fill="none" />
        <Path d={`M0 ${h * 0.78} C ${w * 0.35} ${h * 0.7}, ${w * 0.6} ${h * 0.86}, ${w} ${h * 0.76}`} stroke="#FFFFFF" strokeOpacity={0.07} strokeWidth={8} fill="none" />
        <Path d={`M${w * 0.7} 0 C ${w * 0.62} ${h * 0.3}, ${w * 0.78} ${h * 0.6}, ${w * 0.66} ${h}`} stroke="#FFFFFF" strokeOpacity={0.06} strokeWidth={6} fill="none" />
        {Array.from({ length: 9 }, (_, i) => (
          <Line key={`v${i}`} x1={(w / 9) * i + 12} y1={0} x2={(w / 9) * i - 12} y2={h} stroke="#FFFFFF" strokeOpacity={0.035} strokeWidth={1} />
        ))}
        {Array.from({ length: 12 }, (_, i) => (
          <Line key={`h${i}`} x1={0} y1={(h / 12) * i} x2={w} y2={(h / 12) * i + 10} stroke="#FFFFFF" strokeOpacity={0.035} strokeWidth={1} />
        ))}
      </>
    );
  }, [w, h]);

  return (
    <View style={StyleSheet.absoluteFill} onLayout={onLayout} pointerEvents="none" accessibilityElementsHidden importantForAccessibility="no-hide-descendants">
      {w ? (
        <>
          <Svg width={w} height={h} style={StyleSheet.absoluteFill}>
            <Defs>
              <RadialGradient id="glow" cx={pin.x} cy={pin.y} r={w * 0.7} gradientUnits="userSpaceOnUse">
                <Stop offset="0" stopColor={BLUE} stopOpacity={0.38} />
                <Stop offset="1" stopColor={BLUE} stopOpacity={0} />
              </RadialGradient>
            </Defs>
            <Circle cx={pin.x} cy={pin.y} r={w * 0.7} fill="url(#glow)" />
            {roads}
          </Svg>

          {/* Cidade: prestadores a cintilar. */}
          {CITY.map((p, i) => {
            const { x, y } = at(p);
            const op = twinkle.interpolate({ inputRange: [0, 1], outputRange: i % 2 ? [0.18, 0.5] : [0.5, 0.18] });
            return <Animated.View key={i} style={[styles.cityDot, { left: x - 3, top: y - 3, opacity: op }]} />;
          })}

          {/* Ligações pedido → prestadores. */}
          {s.providers.map((p, i) => {
            const q = at(p);
            const isChosen = i === s.chosen;
            return (
              <Animated.View key={`${index}-l${i}`} style={[StyleSheet.absoluteFill, { opacity: lines[i] }]}>
                <Svg width={w} height={h}>
                  <Line x1={pin.x} y1={pin.y} x2={q.x} y2={q.y} stroke={isChosen ? MINT : '#FFFFFF'} strokeOpacity={isChosen ? 0.9 : 0.35} strokeWidth={isChosen ? 2 : 1.25} strokeDasharray={isChosen ? undefined : '4 6'} strokeLinecap="round" />
                </Svg>
              </Animated.View>
            );
          })}

          {/* Prestadores do cenário. */}
          {s.providers.map((p, i) => {
            const { x, y } = at(p);
            return (
              <Animated.View key={`${index}-p${i}`} style={[styles.provider, { left: x - 15, top: y - 15, opacity: lines[i] }]}>
                <CategoryIcon name={area.icon} size={15} color="#FFFFFF" />
              </Animated.View>
            );
          })}

          {/* O encontro: o prestador escolhido fica mint. */}
          <Animated.View style={[styles.provider, styles.chosen, { left: chosen.x - 17, top: chosen.y - 17, opacity: match, transform: [{ scale: matchScale }] }]}>
            <CategoryIcon name={area.icon} size={17} color="#FFFFFF" />
          </Animated.View>

          {/* Ondas de procura à volta do pedido. */}
          {[0, 1, 2].map((k) => {
            const r = Animated.modulo(Animated.add(ripple, k / 3), 1);
            return (
              <Animated.View
                key={k}
                style={[styles.ripple, {
                  left: pin.x - 30, top: pin.y - 30,
                  opacity: r.interpolate({ inputRange: [0, 1], outputRange: [0.55, 0] }),
                  transform: [{ scale: r.interpolate({ inputRange: [0, 1], outputRange: [0.3, 3.2] }) }],
                }]}
              />
            );
          })}
          <View style={[styles.pin, { left: pin.x - 9, top: pin.y - 9 }]} />

          {/* 1. O pedido. */}
          <Animated.View style={[styles.bubble, { top: pin.y - 66, left: w * 0.5 - Math.min(150, w * 0.42), width: Math.min(300, w * 0.84), opacity: ask }]}>
            <View style={[styles.bubbleIcon, { backgroundColor: area.bg }]}>
              <CategoryIcon name={area.icon} size={14} color={area.fg} />
            </View>
            <Text style={styles.bubbleText} numberOfLines={1}>{s.ask}</Text>
          </Animated.View>

          {/* 3. O cartão do prestador encontrado. */}
          <Animated.View style={[styles.card, { left: cardX, top: cardY, width: cardW, opacity: match }]}>
            <View style={[styles.avatar, { backgroundColor: area.bg }]}>
              <Text style={[styles.avatarText, { color: area.fg }]}>{s.who.split(' ').map((n) => n[0]).slice(0, 2).join('')}</Text>
            </View>
            <View style={{ flex: 1 }}>
              <Text style={styles.cardTitle} numberOfLines={1}>{s.who}</Text>
              <Text style={styles.cardMeta} numberOfLines={1}>{s.detail}</Text>
            </View>
            <View style={styles.okDot} />
          </Animated.View>

          {/* Os três passos, sincronizados com a animação. */}
          <View style={styles.steps}>
            {['Pede', 'Compara', 'Resolve'].map((label, i) => (
              <Animated.View key={label} style={[styles.step, { opacity: step(i) }]}>
                <Text style={[styles.stepNum, i === 2 && { backgroundColor: MINT }]}>{i + 1}</Text>
                <Text style={styles.stepText} numberOfLines={1}>{label}</Text>
              </Animated.View>
            ))}
          </View>
        </>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  cityDot: { position: 'absolute', width: 6, height: 6, borderRadius: 3, backgroundColor: '#FFFFFF' },
  provider: {
    position: 'absolute', width: 30, height: 30, borderRadius: 15, alignItems: 'center', justifyContent: 'center',
    backgroundColor: 'rgba(255,255,255,0.12)', borderWidth: 1, borderColor: 'rgba(255,255,255,0.35)',
  },
  chosen: { width: 34, height: 34, borderRadius: 17, backgroundColor: MINT, borderColor: '#FFFFFF', borderWidth: 2 },
  ripple: { position: 'absolute', width: 60, height: 60, borderRadius: 30, borderWidth: 1.5, borderColor: '#7FA0FF' },
  pin: { position: 'absolute', width: 18, height: 18, borderRadius: 9, backgroundColor: BLUE, borderWidth: 3, borderColor: '#FFFFFF' },
  bubble: {
    position: 'absolute', flexDirection: 'row', alignItems: 'center', gap: 8, paddingVertical: 8, paddingHorizontal: 10,
    borderRadius: 14, backgroundColor: '#FFFFFF',
    shadowColor: '#000', shadowOpacity: 0.25, shadowRadius: 12, shadowOffset: { width: 0, height: 6 }, elevation: 6,
  },
  bubbleIcon: { width: 24, height: 24, borderRadius: 12, alignItems: 'center', justifyContent: 'center' },
  bubbleText: { flex: 1, fontFamily: font.medium, fontSize: 13.5, color: '#0B1B33' },
  card: {
    position: 'absolute', flexDirection: 'row', alignItems: 'center', gap: 10, padding: 10, borderRadius: 14,
    backgroundColor: '#FFFFFF', borderLeftWidth: 3, borderLeftColor: MINT,
    shadowColor: '#000', shadowOpacity: 0.25, shadowRadius: 12, shadowOffset: { width: 0, height: 6 }, elevation: 6,
  },
  avatar: { width: 34, height: 34, borderRadius: 17, alignItems: 'center', justifyContent: 'center' },
  avatarText: { fontFamily: font.heading, fontSize: 13 },
  cardTitle: { fontFamily: font.semibold, fontSize: 13.5, color: '#0B1B33' },
  cardMeta: { fontFamily: font.body, fontSize: 11.5, color: '#556175', marginTop: 1 },
  okDot: { width: 8, height: 8, borderRadius: 4, backgroundColor: MINT },
  steps: { position: 'absolute', left: 24, right: 24, bottom: 40, flexDirection: 'row', justifyContent: 'center', gap: 22 },
  step: { flexDirection: 'row', alignItems: 'center', gap: 6, flexShrink: 1 },
  stepNum: {
    width: 18, height: 18, borderRadius: 9, overflow: 'hidden', textAlign: 'center', lineHeight: 18,
    backgroundColor: BLUE, color: '#FFFFFF', fontFamily: font.semibold, fontSize: 11,
  },
  stepText: { fontFamily: font.medium, fontSize: 13, color: '#FFFFFF', flexShrink: 1 },
});
