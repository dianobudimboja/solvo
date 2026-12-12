/**
 * Cor e fotografia por área de serviço.
 *
 * Cada área tem uma cor própria (ícone `fg` sobre um fundo suave `bg`), para
 * que a grelha seja fácil de ler. A acção (botões, links) continua a ser
 * sempre o azul da marca: estas cores só identificam áreas.
 *
 * FOTOGRAFIAS DE DEMONSTRAÇÃO: imagens livres (Unsplash License / Pexels
 * License), carregadas da internet. Substituir por fotografias reais de
 * prestadores angolanos antes do lançamento. Áreas sem fotografia mostram o
 * bloco colorido com o ícone.
 */
import { useQuery } from '@tanstack/react-query';
import { useCallback } from 'react';

import { api } from './api';
import type { Category } from './types';

export type AreaStyle = { fg: string; bg: string; icon: string; photo?: string };

const unsplash = (id: string) => `https://images.unsplash.com/${id}?w=800&q=70&auto=format&fit=crop`;
const pexels = (id: string) => `https://images.pexels.com/photos/${id}/pexels-photo-${id}.jpeg?auto=compress&cs=tinysrgb&w=800`;

export const AREAS: Record<string, AreaStyle> = {
  beleza: { fg: '#C2255C', bg: '#FDEAF1', icon: 'sparkles', photo: unsplash('photo-1457972729786-0411a3b2b626') },
  reparacoes: { fg: '#C2410C', bg: '#FDEEE6', icon: 'wrench', photo: pexels('6419128') },
  limpeza: { fg: '#0B7563', bg: '#E1F6F1', icon: 'spray-can', photo: unsplash('photo-1740657254989-42fe9c3b8cce') },
  'ar-condicionado': { fg: '#0369A1', bg: '#E0F2FE', icon: 'air-vent', photo: unsplash('photo-1718203862467-c33159fdc504') },
  'agua-energia': { fg: '#8A6300', bg: '#FFF5D6', icon: 'zap', photo: pexels('9875416') },
  electrodomesticos: { fg: '#475569', bg: '#EDF0F4', icon: 'refrigerator', photo: unsplash('photo-1604335399105-a0c585fd81a1') },
  tecnologia: { fg: '#0E7490', bg: '#E0F4F8', icon: 'smartphone', photo: pexels('2136243') },
  digital: { fg: '#4F46E5', bg: '#ECECFD', icon: 'code', photo: pexels('3861958') },
  seguranca: { fg: '#3F6212', bg: '#EEF5E1', icon: 'shield-check', photo: pexels('430208') },
  obras: { fg: '#8A5205', bg: '#FBF0E0', icon: 'paint-roller', photo: pexels('5583116') },
  'casa-jardim': { fg: '#11702F', bg: '#E5F5EA', icon: 'trees', photo: pexels('7728082') },
  familia: { fg: '#A21CAF', bg: '#FBE8FD', icon: 'hand-heart', photo: unsplash('photo-1765896387387-0538bc9f997e') },
  lavandaria: { fg: '#7C3AED', bg: '#F0E9FE', icon: 'shirt', photo: unsplash('photo-1765015981535-40522c75e509') },
  mudancas: { fg: '#1D4ED8', bg: '#E6EDFD', icon: 'truck', photo: unsplash('photo-1707407087163-7ab35bca9ffc') },
  aulas: { fg: '#9333EA', bg: '#F5E9FD', icon: 'graduation-cap', photo: pexels('6929183') },
  eventos: { fg: '#C21F1F', bg: '#FDECEC', icon: 'chef-hat', photo: 'https://images.pexels.com/photos/28074289/pexels-photo-28074289/free-photo-of-african.jpeg?auto=compress&cs=tinysrgb&w=800' },
  auto: { fg: '#57534E', bg: '#F1EFEC', icon: 'car', photo: pexels('5835355') },
  'bem-estar': { fg: '#BE185D', bg: '#FCE7F1', icon: 'heart-pulse', photo: pexels('5473215') },
  negocios: { fg: '#1E3A8A', bg: '#E4E9F5', icon: 'briefcase', photo: pexels('7433865') },
  animais: { fg: '#6D4C1F', bg: '#F5EEE3', icon: 'paw-print', photo: pexels('7469229') },
};

const FALLBACK: AreaStyle = { fg: '#2457F5', bg: '#E8EEFF', icon: 'wrench' };

/** Resolve o estilo de qualquer slug: área (vertical) ou serviço (filho). */
export function useAreaStyle() {
  const { data } = useQuery({ queryKey: ['categories'], queryFn: () => api<Category[]>('/categories/') });
  return useCallback(
    (slug?: string | null): AreaStyle => {
      if (!slug) return FALLBACK;
      if (AREAS[slug]) return AREAS[slug];
      const parent = data?.find((v) => v.children.some((c) => c.slug === slug));
      return (parent && AREAS[parent.slug]) || FALLBACK;
    },
    [data],
  );
}
