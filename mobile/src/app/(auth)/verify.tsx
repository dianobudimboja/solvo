import { router, useLocalSearchParams } from 'expo-router';
import { useState } from 'react';

import { Button, ErrorText, Field, Screen, T } from '@/components/ui';
import { LoginId, useAuth } from '@/lib/auth';

export default function Verify() {
  const params = useLocalSearchParams<{ phone?: string; email?: string }>();
  const id: LoginId = params.email ? { email: params.email } : { phone: params.phone ?? '' };
  const target = params.email ?? params.phone ?? '';
  const { verifyCode, requestCode, updateUser, user } = useAuth();
  const [code, setCode] = useState('');
  const [name, setName] = useState('');
  const [contact, setContact] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const [resent, setResent] = useState(false);
  const needsName = Boolean(user && !user.name);
  // Quem entrou por email precisa de um número para o outro lado o contactar.
  const needsContact = Boolean(user && !user.phone);
  const contactDigits = contact.replace(/\D/g, '').replace(/^244/, '');
  const contactOk = !needsContact || /^9\d{8}$/.test(contactDigits);

  async function verify() {
    setLoading(true);
    setError(null);
    try {
      const res = await verifyCode(id, code);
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
      await updateUser(needsContact ? { name: name.trim(), contact_phone: contactDigits } : { name: name.trim() });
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
        {needsContact ? (
          <Field
            label="Número para contacto"
            value={contact}
            onChangeText={setContact}
            keyboardType="phone-pad"
            autoComplete="tel"
            placeholder="923 456 789"
            hint="Só é mostrado depois de um pedido ser aceite, para se falarem."
          />
        ) : null}
        <ErrorText error={error} />
        <Button title="Continuar" onPress={saveName} loading={loading} disabled={name.trim().length < 2 || !contactOk} />
      </Screen>
    );
  }

  return (
    <Screen edges={['top', 'bottom']}>
      <T v="h1">Introduz o código</T>
      <T muted>
        {params.email ? `Enviámos um email com 6 dígitos para ${target}.` : `Enviámos um SMS com 6 dígitos para ${target}.`}
      </T>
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
            await requestCode(id);
            setResent(true);
          } catch (e) {
            setError(e);
          }
        }}
      />
    </Screen>
  );
}
