import { router, useLocalSearchParams } from 'expo-router';
import { useState } from 'react';

import { Button, ErrorText, Field, Screen, T } from '@/components/ui';
import { useAuth } from '@/lib/auth';

export default function Verify() {
  const { phone } = useLocalSearchParams<{ phone: string }>();
  const { verifyCode, requestCode, updateUser, user } = useAuth();
  const [code, setCode] = useState('');
  const [name, setName] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const [resent, setResent] = useState(false);
  const needsName = Boolean(user && !user.name);

  async function verify() {
    setLoading(true);
    setError(null);
    try {
      const res = await verifyCode(phone, code);
      if (res.user.name) router.replace('/');
    } catch (e) {
      setError(e);
    } finally {
      setLoading(false);
    }
  }

  async function saveName() {
    setLoading(true);
    try {
      await updateUser({ name: name.trim() });
      router.replace('/');
    } catch (e) {
      setError(e);
    } finally {
      setLoading(false);
    }
  }

  if (needsName) {
    return (
      <Screen edges={['top', 'bottom']}>
        <T v="h1">Como te chamas?</T>
        <T muted>O teu nome aparece aos prestadores quando fazes um pedido.</T>
        <Field label="Nome" value={name} onChangeText={setName} autoComplete="name" placeholder="Ex.: Ana Lopes" />
        <ErrorText error={error} />
        <Button title="Continuar" onPress={saveName} loading={loading} disabled={name.trim().length < 2} />
      </Screen>
    );
  }

  return (
    <Screen edges={['top', 'bottom']}>
      <T v="h1">Introduz o código</T>
      <T muted>Enviámos um SMS com 6 dígitos para {phone}.</T>
      <Field
        label="Código"
        value={code}
        onChangeText={(t) => setCode(t.replace(/\D/g, '').slice(0, 6))}
        keyboardType="number-pad"
        autoComplete="one-time-code"
        textContentType="oneTimeCode"
        placeholder="000000"
        style={{ letterSpacing: 8, fontSize: 22 }}
      />
      <ErrorText error={error} />
      <Button title="Entrar" onPress={verify} loading={loading} disabled={code.length !== 6} />
      <Button
        variant="ghost"
        title={resent ? 'Código reenviado' : 'Reenviar código'}
        disabled={resent}
        onPress={async () => {
          try {
            await requestCode(phone);
            setResent(true);
          } catch (e) {
            setError(e);
          }
        }}
      />
    </Screen>
  );
}
