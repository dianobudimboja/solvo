/**
 * Mesma regra que o servidor (backend/apps/core/search.py): sem acentos,
 * cada palavra reduzida a um radical ("canalizador" → "canaliza"), e todas
 * as palavras têm de aparecer.
 */
import { useEffect, useState } from 'react';

export const normalize = (s: string) =>
  s.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase();

const stem = (w: string) => (w.length < 5 ? w : w.slice(0, Math.max(4, w.length - 3)));

export function searchTerms(text: string): string[] {
  return (normalize(text).match(/[a-z0-9]+/g) ?? []).filter((w) => w.length >= 2).map(stem).slice(0, 6);
}

export function matches(haystack: string, terms: string[]) {
  const h = normalize(haystack);
  return terms.length > 0 && terms.every((t) => h.includes(t));
}

/** Valor que só muda depois de `ms` sem alterações (evita um pedido por tecla). */
export function useDebounced<T>(value: T, ms = 300): T {
  const [v, setV] = useState(value);
  useEffect(() => {
    const id = setTimeout(() => setV(value), ms);
    return () => clearTimeout(id);
  }, [value, ms]);
  return v;
}
