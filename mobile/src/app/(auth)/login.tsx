import { router } from 'expo-router';
import { StatusBar } from 'expo-status-bar';
import { useEffect, useState } from 'react';
import { Keyboard, KeyboardAvoidingView, Platform, ScrollView, StyleSheet, Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { SolvoLogo } from '@/components/Logo';
import { MatchAnimation } from '@/components/MatchAnimation';
import { Button, ErrorText, Field, T } from '@/components/ui';
import { useAuth } from '@/lib/auth';
import { font, space, useColors } from '@/lib/theme';

export default function Login() {
  const { requestCode } = useAuth();
  const c = useColors();
  const insets = useSafeAreaInsets();
  const [phone, setPhone] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const [keyboard, setKeyboard] = useState(false);

  // Com o teclado aberto, o espaço é do formulário: a animação recolhe-se.
  useEffect(() => {
    const show = Keyboard.addListener(Platform.OS === 'ios' ? 'keyboardWillShow' : 'keyboardDidShow', () => setKeyboard(true));
    const hide = Keyboard.addListener(Platform.OS === 'ios' ? 'keyboardWillHide' : 'keyboardDidHide', () => setKeyboard(false));
    return () => { show.remove(); hide.remove(); };
  }, []);

  const digits = phone.replace(/\D/g, '');
  const valid = /^9\d{8}$/.test(digits.replace(/^244/, ''));

  async function submit() {
    setLoading(true);
    setError(null);
    try {
      await requestCode(digits);
      router.push({ pathname: '/verify', params: { phone: digits } });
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
          {!keyboard ? <MatchAnimation /> : null}
          <View style={styles.brand}>
            <SolvoLogo variant="light" height={34} />
            {!keyboard ? (
              <Text style={styles.headline}>
                Diz o que precisas.{'\n'}
                <Text style={{ color: c.mint }}>O Solvo resolve.</Text>
              </Text>
            ) : null}
          </View>
        </View>

        <View style={[styles.sheet, { backgroundColor: c.surface, paddingBottom: Math.max(insets.bottom, space[4]) }]}>
          <ScrollView keyboardShouldPersistTaps="handled" bounces={false} contentContainerStyle={{ gap: space[4] }}>
            <View style={{ gap: space[1] }}>
              <T v="h2">Entra no Solvo</T>
              <T v="label" muted>Clientes e prestadores entram da mesma forma: só com o número.</T>
            </View>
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
            <ErrorText error={error} />
            <Button title="Receber código" onPress={submit} loading={loading} disabled={!valid} />
            <T v="caption" color={c.inkMuted} style={{ textAlign: 'center' }}>
              Ao continuar, aceitas os Termos e a Política de Privacidade do Solvo.
            </T>
          </ScrollView>
        </View>
      </KeyboardAvoidingView>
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
