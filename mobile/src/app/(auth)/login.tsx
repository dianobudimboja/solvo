import { router } from 'expo-router';
import { useState } from 'react';
import { KeyboardAvoidingView, Platform, View } from 'react-native';

import { Button, ErrorText, Field, Screen, T } from '@/components/ui';
import { useAuth } from '@/lib/auth';
import { space, useColors } from '@/lib/theme';

export default function Login() {
  const { requestCode } = useAuth();
  const c = useColors();
  const [phone, setPhone] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<unknown>(null);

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
    <KeyboardAvoidingView style={{ flex: 1 }} behavior={Platform.OS === 'ios' ? 'padding' : undefined}>
      <Screen edges={['top', 'bottom']}>
        <View style={{ gap: space[2], marginTop: space[7] }}>
          <T v="display">solvo</T>
          <T v="bodyLg" muted>Diz o que precisas. O Solvo resolve.</T>
        </View>
        <View style={{ gap: space[4], marginTop: space[6] }}>
          <Field
            label="Número de telemóvel"
            placeholder="923 456 789"
            keyboardType="phone-pad"
            autoComplete="tel"
            value={phone}
            onChangeText={setPhone}
            hint="Enviamos um código por SMS. Não precisas de palavra-passe."
          />
          <ErrorText error={error} />
          <Button title="Receber código" onPress={submit} loading={loading} disabled={!valid} />
        </View>
        <T v="caption" color={c.inkMuted} style={{ marginTop: space[5] }}>
          Ao continuar, aceitas os Termos e a Política de Privacidade do Solvo.
        </T>
      </Screen>
    </KeyboardAvoidingView>
  );
}
