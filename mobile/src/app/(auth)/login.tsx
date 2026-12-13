import { router } from 'expo-router';
import { StatusBar } from 'expo-status-bar';
import { useCallback, useEffect, useRef, useState } from 'react';
import { Animated, Easing, Keyboard, KeyboardAvoidingView, Platform, ScrollView, StyleSheet, Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { BrandIntro, introAlreadyPlayed, LOGO_HEIGHT } from '@/components/BrandIntro';
import { SolvoLogo } from '@/components/Logo';
import { MatchAnimation } from '@/components/MatchAnimation';
import { Button, ErrorText, Field, T } from '@/components/ui';
import { useAuth } from '@/lib/auth';
import { font, space, useColors } from '@/lib/theme';

export default function Login() {
  const { requestCode } = useAuth();
  const c = useColors();
  const insets = useSafeAreaInsets();
  const [mode, setMode] = useState<'phone' | 'email'>('phone');
  const [phone, setPhone] = useState('');
  const [email, setEmail] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const [keyboard, setKeyboard] = useState(false);

  // Entrada da marca: o logótipo vem do centro até aqui; depois entra o resto.
  const [introDone, setIntroDone] = useState(introAlreadyPlayed);
  const [logoTarget, setLogoTarget] = useState<{ x: number; y: number } | null>(null);
  const slot = useRef<React.ComponentRef<typeof View>>(null);
  const reveal = useRef(new Animated.Value(introAlreadyPlayed() ? 1 : 0)).current;
  const measureSlot = () => slot.current?.measureInWindow((x: number, y: number) => setLogoTarget({ x, y }));
  const finishIntro = useCallback(() => {
    setIntroDone(true);
    Animated.timing(reveal, { toValue: 1, duration: 500, easing: Easing.out(Easing.cubic), useNativeDriver: true }).start();
  }, [reveal]);
  const rise = (d: number) => ({ opacity: reveal, transform: [{ translateY: reveal.interpolate({ inputRange: [0, 1], outputRange: [d, 0] }) }] });

  // Com o teclado aberto, o espaço é do formulário: a animação recolhe-se.
  useEffect(() => {
    const show = Keyboard.addListener(Platform.OS === 'ios' ? 'keyboardWillShow' : 'keyboardDidShow', () => setKeyboard(true));
    const hide = Keyboard.addListener(Platform.OS === 'ios' ? 'keyboardWillHide' : 'keyboardDidHide', () => setKeyboard(false));
    return () => { show.remove(); hide.remove(); };
  }, []);

  const digits = phone.replace(/\D/g, '');
  const emailValue = email.trim().toLowerCase();
  const valid = mode === 'phone'
    ? /^9\d{8}$/.test(digits.replace(/^244/, ''))
    : /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(emailValue);

  async function submit() {
    setLoading(true);
    setError(null);
    try {
      if (mode === 'phone') {
        await requestCode({ phone: digits });
        router.push({ pathname: '/verify', params: { phone: digits } });
      } else {
        await requestCode({ email: emailValue });
        router.push({ pathname: '/verify', params: { email: emailValue } });
      }
    } catch (e) {
      setError(e);
    } finally {
      setLoading(false);
    }
  }

  return (
    <View style={[styles.root, { backgroundColor: c.navy }]}>
      <StatusBar style="light" />
      <KeyboardAvoidingView style={{ flex: 1 }} behavior={Platform.OS === 'ios' ? 'padding' : undefined}>
        <View style={[styles.hero, { paddingTop: insets.top + space[4] }]}>
          {!keyboard ? (
            <Animated.View style={[StyleSheet.absoluteFill, { opacity: reveal }]}>
              <MatchAnimation />
            </Animated.View>
          ) : null}
          <View style={styles.brand}>
            <View ref={slot} onLayout={measureSlot} style={{ alignSelf: 'flex-start', opacity: introDone ? 1 : 0 }}>
              <SolvoLogo variant="light" height={LOGO_HEIGHT} />
            </View>
            {!keyboard ? (
              <Animated.Text style={[styles.headline, rise(14)]}>
                Diz o que precisas.{'\n'}
                <Text style={{ color: c.mint }}>O Solvo resolve.</Text>
              </Animated.Text>
            ) : null}
          </View>
        </View>

        <Animated.View style={[styles.sheet, rise(60), { backgroundColor: c.surface, paddingBottom: Math.max(insets.bottom, space[4]) }]}>
          <ScrollView keyboardShouldPersistTaps="handled" bounces={false} contentContainerStyle={{ gap: space[4] }}>
            <View style={{ gap: space[1] }}>
              <T v="h2">Entra no Solvo</T>
              <T v="label" muted>
                {mode === 'phone'
                  ? 'Clientes e prestadores entram da mesma forma: só com o número.'
                  : 'Entra com o teu email. Sem palavra-passe, sem custos.'}
              </T>
            </View>
            {mode === 'phone' ? (
              <Field
                label="Número de telemóvel"
                placeholder="923 456 789"
                keyboardType="phone-pad"
                autoComplete="tel"
                textContentType="telephoneNumber"
                value={phone}
                onChangeText={setPhone}
                returnKeyType="done"
                onSubmitEditing={() => valid && submit()}
                hint="Enviamos um código por SMS. Não precisas de palavra-passe."
              />
            ) : (
              <Field
                label="Email"
                placeholder="o.teu@email.com"
                keyboardType="email-address"
                autoCapitalize="none"
                autoCorrect={false}
                autoComplete="email"
                textContentType="emailAddress"
                value={email}
                onChangeText={setEmail}
                returnKeyType="done"
                onSubmitEditing={() => valid && submit()}
                hint="Enviamos um código para o teu email. Confirma também o spam."
              />
            )}
            <ErrorText error={error} />
            <Button title="Receber código" onPress={submit} loading={loading} disabled={!valid} />
            <Button
              variant="ghost"
              title={mode === 'phone' ? 'Prefiro entrar com email' : 'Prefiro entrar com o telemóvel'}
              onPress={() => { setError(null); setMode(mode === 'phone' ? 'email' : 'phone'); }}
            />
            <T v="caption" color={c.inkMuted} style={{ textAlign: 'center' }}>
              Ao continuar, aceitas os Termos e a Política de Privacidade do Solvo.
            </T>
          </ScrollView>
        </Animated.View>
      </KeyboardAvoidingView>
      {!introDone ? <BrandIntro target={logoTarget} onDone={finishIntro} /> : null}
    </View>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1 },
  hero: { flex: 1, minHeight: 120, overflow: 'hidden' },
  brand: { paddingHorizontal: space[5], gap: space[4] },
  headline: { fontFamily: font.display, fontSize: 28, lineHeight: 34, color: '#FFFFFF', letterSpacing: -0.4 },
  sheet: {
    marginTop: -space[5], borderTopLeftRadius: 28, borderTopRightRadius: 28,
    paddingHorizontal: space[5], paddingTop: space[5],
    shadowColor: '#000', shadowOpacity: 0.18, shadowRadius: 20, shadowOffset: { width: 0, height: -6 }, elevation: 12,
  },
});
