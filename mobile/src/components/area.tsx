import { useState } from 'react';
import { Image, StyleProp, StyleSheet, Text, View, ViewStyle } from 'react-native';

import type { AreaStyle } from '@/lib/categoryStyle';
import { font, radius, space } from '@/lib/theme';

import { CategoryIcon } from './ui';

/**
 * Fotografia da área, com o bloco colorido + ícone como alternativa quando
 * não há fotografia ou ela não carrega (sem rede, link partido).
 */
export function AreaPhoto({ area, icon, height = 140, title, subtitle, style }: {
  area: AreaStyle; icon: string; height?: number; title?: string; subtitle?: string; style?: StyleProp<ViewStyle>;
}) {
  const [failed, setFailed] = useState(false);
  const showPhoto = area.photo && !failed;

  return (
    <View style={[{ height, borderRadius: radius.lg, overflow: 'hidden', backgroundColor: area.bg }, style]}>
      {showPhoto ? (
        <Image
          source={{ uri: area.photo }}
          style={StyleSheet.absoluteFill}
          resizeMode="cover"
          onError={() => setFailed(true)}
          accessibilityIgnoresInvertColors
        />
      ) : (
        // Sem foto: com título, o ícone vai para o canto (não colide com o texto).
        <View style={[StyleSheet.absoluteFill, title
          ? { alignItems: 'flex-end', justifyContent: 'flex-start', padding: space[3] }
          : { alignItems: 'center', justifyContent: 'center' }]}>
          <CategoryIcon name={icon} size={title ? Math.min(34, height * 0.26) : Math.min(56, height * 0.4)} color={area.fg} />
        </View>
      )}
      {title ? (
        <View style={styles.caption}>
          {/* Faixa escura discreta só por baixo do texto, para ler sobre qualquer foto. */}
          <View style={[StyleSheet.absoluteFill, { backgroundColor: showPhoto ? 'rgba(11,27,51,0.55)' : 'transparent' }]} />
          <Text numberOfLines={2} style={[styles.title, { color: showPhoto ? '#FFFFFF' : area.fg }]}>{title}</Text>
          {subtitle ? <Text style={[styles.subtitle, { color: showPhoto ? 'rgba(255,255,255,0.85)' : area.fg }]}>{subtitle}</Text> : null}
        </View>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  caption: { position: 'absolute', left: 0, right: 0, bottom: 0, paddingHorizontal: space[3], paddingVertical: space[2] },
  title: { fontFamily: font.heading, fontSize: 15, lineHeight: 20 },
  subtitle: { fontFamily: font.medium, fontSize: 12, lineHeight: 16, marginTop: 1 },
});
