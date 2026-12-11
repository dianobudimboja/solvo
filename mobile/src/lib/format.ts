import type { JobStatus, Proposal, RequestStatus } from './types';

export function kz(value: string | number | null | undefined) {
  if (value === null || value === undefined || value === '') return null;
  const n = Math.round(Number(value));
  // "15 000 Kz": espaço como separador de milhares, como em Angola.
  return `${n.toString().replace(/\B(?=(\d{3})+(?!\d))/g, ' ')} Kz`;
}

/** "+244923456789" → "+244 923 456 789" */
export function phone(e164: string) {
  const m = e164.match(/^\+244(\d{3})(\d{3})(\d{3})$/);
  return m ? `+244 ${m[1]} ${m[2]} ${m[3]}` : e164;
}

export function shortDate(iso: string | null | undefined) {
  if (!iso) return '';
  const d = new Date(iso);
  const months = ['jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov', 'dez'];
  const hh = String(d.getHours()).padStart(2, '0');
  const mm = String(d.getMinutes()).padStart(2, '0');
  return `${d.getDate()} ${months[d.getMonth()]}, ${hh}:${mm}`;
}

export function timeAgo(iso: string | null | undefined) {
  if (!iso) return '';
  const s = Math.max(0, (Date.now() - new Date(iso).getTime()) / 1000);
  if (s < 60) return 'agora';
  if (s < 3600) return `há ${Math.floor(s / 60)} min`;
  if (s < 86400) return `há ${Math.floor(s / 3600)} h`;
  return `há ${Math.floor(s / 86400)} d`;
}

export const jobStatusLabel: Record<JobStatus, string> = {
  requested: 'Pedido',
  accepted: 'Aceite',
  in_progress: 'Em curso',
  completed: 'Concluído',
  declined: 'Recusado',
  cancelled: 'Cancelado',
};

export const requestStatusLabel: Record<RequestStatus, string> = {
  open: 'Aberto',
  assigned: 'Atribuído',
  cancelled: 'Cancelado',
  expired: 'Expirado',
};

export const proposalStatusLabel: Record<Proposal['status'], string> = {
  pending: 'Pendente',
  accepted: 'Aceite',
  rejected: 'Recusada',
  not_selected: 'Não escolhida',
  withdrawn: 'Retirada',
};

export type Tone = 'neutral' | 'info' | 'success' | 'warning' | 'danger';

export const jobStatusTone: Record<JobStatus, Tone> = {
  requested: 'warning',
  accepted: 'info',
  in_progress: 'info',
  completed: 'success',
  declined: 'neutral',
  cancelled: 'neutral',
};
