import { useState } from 'react';
import { Image, StyleProp, StyleSheet, Text, View, ViewStyle } from 'react-native';

import type { AreaStyle } from '@/lib/categoryStyle';
import { font, radius, space } from '@/lib/theme';

import { CategoryIcon } from './ui';

/**
 * Fotografia da área, com o bloco colorido + ícone como alternativa quando
 * não há fotografia ou ela não carrega (sem rede, link partido).
 */
export function AreaPhoto({ area, icon, height = 140, title, style }: {
  area: AreaStyle; icon: string; height?: number; title?: string; style?: StyleProp<ViewStyle>;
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
        <View style={[StyleSheet.absoluteFill, { alignItems: 'center', justifyContent: 'center' }]}>
          <CategoryIcon name={icon} size={Math.min(56, height * 0.4)} color={area.fg} />
        </View>
      )}
      {title ? (
        <View style={styles.caption}>
          {/* Faixa escura discreta só por baixo do texto, para ler sobre qualquer foto. */}
          <View style={[StyleSheet.absoluteFill, { backgroundColor: showPhoto ? 'rgba(11,27,51,0.55)' : 'transparent' }]} />
          <Text numberOfLines={2} style={[styles.title, { color: showPhoto ? '#FFFFFF' : area.fg }]}>{title}</Text>
        </View>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  caption: { position: 'absolute', left: 0, right: 0, bottom: 0, paddingHorizontal: space[3], paddingVertical: space[2] },
  title: { fontFamily: font.heading, fontSize: 15, lineHeight: 20 },
});
