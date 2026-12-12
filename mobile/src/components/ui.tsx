/**
 * Componentes base do Solvo, desenhados a partir do design system:
 * calma, uma acção principal por ecrã, confiança visível.
 */
import {
  AirVent, BadgeCheck, Briefcase, Car, ChefHat, CircleHelp, Code, GraduationCap, HandHeart, HeartPulse, LucideIcon, PaintRoller, PawPrint, Refrigerator, ShieldCheck, Shirt, Smartphone, Sparkles, SprayCan, Star, Trees, Truck, Wrench, Zap,
} from 'lucide-react-native';
import { ReactNode, useEffect, useState } from 'react';
import {
  ActivityIndicator, Image, Pressable, ScrollView, StyleProp, StyleSheet, Text, TextInput, TextInputProps,
  TextStyle, View, ViewStyle,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { Tone } from '@/lib/format';
import { font, radius, space, type, useColors } from '@/lib/theme';

// --- Texto -----------------------------------------------------------------

type Variant = keyof typeof type;

export function T({ v = 'body', muted, color, style, children, numberOfLines, fit }: {
  v?: Variant; muted?: boolean; color?: string; style?: StyleProp<TextStyle>; children: ReactNode;
  numberOfLines?: number; fit?: boolean;
}) {
  const c = useColors();
  return (
    <Text numberOfLines={numberOfLines} adjustsFontSizeToFit={fit} minimumFontScale={0.8} style={[type[v], { color: color ?? (muted ? c.inkMuted : c.ink) }, style]}>
      {children}
    </Text>
  );
}

// --- Ecrã ------------------------------------------------------------------

export function Screen({ children, scroll = true, padded = true, edges = ['top'] }: {
  children: ReactNode; scroll?: boolean; padded?: boolean; edges?: ('top' | 'bottom')[];
}) {
  const c = useColors();
  const inner = <View style={[padded && { padding: space[4], gap: space[4] }]}>{children}</View>;
  return (
    <SafeAreaView edges={edges} style={{ flex: 1, backgroundColor: c.surface }}>
      {scroll ? <ScrollView keyboardShouldPersistTaps="handled" contentContainerStyle={{ paddingBottom: space[6] }}>{inner}</ScrollView> : inner}
    </SafeAreaView>
  );
}

// --- Botões ----------------------------------------------------------------

export function Button({ title, onPress, variant = 'primary', loading, disabled, icon, style }: {
  title: string; onPress?: () => void; variant?: 'primary' | 'secondary' | 'danger' | 'ghost';
  loading?: boolean; disabled?: boolean; icon?: LucideIcon; style?: StyleProp<ViewStyle>;
}) {
  const c = useColors();
  const palette = {
    primary: { bg: c.blue, fg: c.onBlue, border: c.blue },
    secondary: { bg: 'transparent', fg: c.ink, border: c.lineStrong },
    danger: { bg: 'transparent', fg: c.danger, border: c.danger },
    ghost: { bg: 'transparent', fg: c.blue, border: 'transparent' },
  }[variant];
  const Icon = icon;
  return (
    <Pressable
      accessibilityRole="button"
      onPress={onPress}
      disabled={disabled || loading}
      style={({ pressed }) => [
        styles.button,
        { backgroundColor: pressed && variant === 'primary' ? c.blueStrong : palette.bg, borderColor: palette.border },
        (disabled || loading) && { opacity: 0.5 },
        style,
      ]}
    >
      {loading ? (
        <ActivityIndicator color={palette.fg} />
      ) : (
        <>
          {Icon ? <Icon size={18} color={palette.fg} /> : null}
          <Text style={[type.label, { fontFamily: font.semibold, color: palette.fg, fontSize: 15 }]}>{title}</Text>
        </>
      )}
    </Pressable>
  );
}

// --- Campos ----------------------------------------------------------------

export function Field({ label, hint, error, style, ...props }: TextInputProps & {
  label: string; hint?: string; error?: string | null;
}) {
  const c = useColors();
  return (
    <View style={{ gap: space[1] }}>
      <T v="label">{label}</T>
      <TextInput
        placeholderTextColor={c.inkMuted}
        style={[
          type.body,
          styles.input,
          { color: c.ink, borderColor: error ? c.danger : c.lineStrong, backgroundColor: c.surface },
          props.multiline && { minHeight: 96, textAlignVertical: 'top', paddingTop: space[3] },
          style,
        ]}
        {...props}
      />
      {error ? <T v="caption" color={c.danger}>{error}</T> : hint ? <T v="caption" muted>{hint}</T> : null}
    </View>
  );
}

// --- Superfícies -----------------------------------------------------------

export function Card({ children, onPress, style }: { children: ReactNode; onPress?: () => void; style?: StyleProp<ViewStyle> }) {
  const c = useColors();
  const base = [styles.card, { backgroundColor: c.surfaceRaised, borderColor: c.line }, style];
  if (!onPress) return <View style={base}>{children}</View>;
  return (
    <Pressable onPress={onPress} style={({ pressed }) => [...base, pressed && { opacity: 0.85 }]}>
      {children}
    </Pressable>
  );
}

export function Chip({ label, selected, onPress }: { label: string; selected?: boolean; onPress?: () => void }) {
  const c = useColors();
  return (
    <Pressable
      onPress={onPress}
      style={[styles.chip, { backgroundColor: selected ? c.blueSoft : c.surfaceAlt, borderColor: selected ? c.blue : 'transparent' }]}
    >
      <T v="label" color={selected ? c.blue : c.ink}>{label}</T>
    </Pressable>
  );
}

export function Badge({ label, tone = 'neutral' }: { label: string; tone?: Tone }) {
  const c = useColors();
  const map = {
    neutral: { bg: c.surfaceAlt, fg: c.inkMuted },
    info: { bg: c.blueSoft, fg: c.blue },
    success: { bg: c.mintSoft, fg: c.success },
    warning: { bg: c.surfaceAlt, fg: c.warning },
    danger: { bg: c.surfaceAlt, fg: c.danger },
  }[tone];
  return (
    <View style={[styles.badge, { backgroundColor: map.bg }]}>
      <T v="caption" color={map.fg}>{label}</T>
    </View>
  );
}

export function VerifiedBadge() {
  const c = useColors();
  return (
    <View style={[styles.badge, { backgroundColor: c.mintSoft, flexDirection: 'row', gap: 4, alignItems: 'center' }]}>
      <BadgeCheck size={14} color={c.mint} />
      <T v="caption" color={c.success}>Verificado</T>
    </View>
  );
}

export function Rating({ avg, count }: { avg: string | number; count: number }) {
  const c = useColors();
  if (!count) return <T v="caption" muted>Sem avaliações</T>;
  return (
    <View style={{ flexDirection: 'row', alignItems: 'center', gap: 4 }}>
      <Star size={14} color={c.ink} fill={c.ink} />
      <T v="label">{Number(avg).toFixed(1)}</T>
      <T v="caption" muted>({count})</T>
    </View>
  );
}

export function StarInput({ value, onChange }: { value: number; onChange: (n: number) => void }) {
  const c = useColors();
  return (
    <View style={{ flexDirection: 'row', gap: space[2] }}>
      {[1, 2, 3, 4, 5].map((n) => (
        <Pressable key={n} onPress={() => onChange(n)} accessibilityLabel={`${n} estrelas`} hitSlop={6}>
          <Star size={32} color={c.blue} fill={n <= value ? c.blue : 'transparent'} />
        </Pressable>
      ))}
    </View>
  );
}

/** Foto (ou logótipo) com as iniciais como alternativa se não houver ou falhar. */
export function Avatar({ name, uri, size = 48, rounded }: {
  name: string; uri?: string | null; size?: number; rounded?: number;
}) {
  const c = useColors();
  const [failed, setFailed] = useState(false);
  useEffect(() => setFailed(false), [uri]);
  const initials = name.split(' ').filter(Boolean).slice(0, 2).map((w) => w[0]?.toUpperCase()).join('');
  const borderRadius = rounded ?? size / 2;
  return (
    <View style={{
      width: size, height: size, borderRadius, overflow: 'hidden', backgroundColor: c.blueSoft,
      alignItems: 'center', justifyContent: 'center', borderWidth: uri && !failed ? StyleSheet.hairlineWidth : 0, borderColor: c.line,
    }}>
      {uri && !failed ? (
        <Image
          source={{ uri }}
          style={{ width: size, height: size }}
          resizeMode="cover"
          onError={() => setFailed(true)}
          accessibilityLabel={`Foto de ${name}`}
        />
      ) : (
        <Text style={{ fontFamily: font.heading, color: c.blue, fontSize: size * 0.36 }}>{initials || '?'}</Text>
      )}
    </View>
  );
}

export function Segmented<K extends string>({ value, options, onChange }: {
  value: K; options: { key: K; label: string }[]; onChange: (k: K) => void;
}) {
  const c = useColors();
  return (
    <View style={[styles.segmented, { backgroundColor: c.surfaceAlt }]}>
      {options.map((o) => (
        <Pressable key={o.key} onPress={() => onChange(o.key)}
          style={[styles.segment, o.key === value && { backgroundColor: c.surfaceRaised, borderColor: c.line, borderWidth: 1 }]}>
          <T v="label" color={o.key === value ? c.ink : c.inkMuted}>{o.label}</T>
        </Pressable>
      ))}
    </View>
  );
}

// --- Estados ---------------------------------------------------------------

export function Loading() {
  const c = useColors();
  return <ActivityIndicator style={{ padding: space[6] }} color={c.blue} />;
}

export function Empty({ title, text, action }: { title: string; text?: string; action?: ReactNode }) {
  return (
    <View style={{ alignItems: 'center', paddingVertical: space[7], gap: space[2] }}>
      <T v="h3" style={{ textAlign: 'center' }}>{title}</T>
      {text ? <T muted style={{ textAlign: 'center' }}>{text}</T> : null}
      {action}
    </View>
  );
}

export function ErrorText({ error }: { error: unknown }) {
  const c = useColors();
  if (!error) return null;
  const msg = error instanceof Error ? error.message : String(error);
  return <T v="label" color={c.danger}>{msg}</T>;
}

export function Row({ children, gap = space[2], style }: { children: ReactNode; gap?: number; style?: StyleProp<ViewStyle> }) {
  return <View style={[{ flexDirection: 'row', alignItems: 'center', gap }, style]}>{children}</View>;
}

// --- Ícones de categoria ---------------------------------------------------

const ICONS: Record<string, LucideIcon> = {
  sparkles: Sparkles, wrench: Wrench, 'air-vent': AirVent, 'spray-can': SprayCan, shirt: Shirt,
  refrigerator: Refrigerator, smartphone: Smartphone, 'paint-roller': PaintRoller, truck: Truck,
  'graduation-cap': GraduationCap, 'chef-hat': ChefHat, trees: Trees, car: Car,
  'heart-pulse': HeartPulse, briefcase: Briefcase,
  code: Code, zap: Zap, 'shield-check': ShieldCheck, 'hand-heart': HandHeart, 'paw-print': PawPrint,
};

export function CategoryIcon({ name, size = 24, color }: { name: string; size?: number; color?: string }) {
  const c = useColors();
  const Icon = ICONS[name] ?? CircleHelp;
  return <Icon size={size} color={color ?? c.ink} strokeWidth={1.75} />;
}

const styles = StyleSheet.create({
  button: {
    minHeight: 48, borderRadius: radius.md, borderWidth: 1, paddingHorizontal: space[4],
    flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: space[2],
  },
  input: { minHeight: 48, borderWidth: 1, borderRadius: radius.md, paddingHorizontal: space[3] },
  card: { borderWidth: 1, borderRadius: radius.lg, padding: space[4], gap: space[2] },
  chip: { paddingHorizontal: space[3], paddingVertical: space[2], borderRadius: radius.sm, borderWidth: 1 },
  badge: { alignSelf: 'flex-start', paddingHorizontal: space[2], paddingVertical: 2, borderRadius: radius.sm },
  segmented: { flexDirection: 'row', borderRadius: radius.md, padding: 4 },
  segment: { flex: 1, alignItems: 'center', paddingVertical: space[2], borderRadius: radius.md - 2 },
});
