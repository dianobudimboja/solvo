// Tipos da API do Solvo (espelham os serializers do backend).

export type Paginated<T> = { count: number; next: string | null; previous: string | null; results: T[] };
export type LatLng = { lat: number; lng: number };

export type User = {
  id: number;
  /** Identidade de login por SMS; null em contas criadas por email. */
  phone: string | null;
  email: string | null;
  /** Número indicado para contacto (contas por email). */
  contact_phone: string;
  name: string;
  avatar: string | null;
  is_provider: boolean;
  created_at: string;
};

export type PublicUser = { id: number; name: string; avatar: string | null };

export type CategoryChild = { id: number; name: string; slug: string; icon: string };
export type Category = CategoryChild & { children: CategoryChild[] };

export type Offer = {
  id: number;
  category: string;
  title: string;
  description: string;
  price_from: string | null;
  is_active: boolean;
};

export type ProviderCard = {
  id: number;
  display_name: string;
  kind: 'individual' | 'company';
  avatar: string | null;
  address_text: string;
  categories: CategoryChild[];
  is_verified: boolean;
  rating_avg: string;
  rating_count: number;
  jobs_completed: number;
  distance_km: number | null;
  price_from: string | null;
};

export type ProviderDetail = ProviderCard & {
  user_id: number;
  /** Só empresas: ponto exacto no mapa. */
  map_location: LatLng | null;
  bio: string;
  radius_km: number;
  is_available: boolean;
  offers: Offer[];
  photos: { id: number; image: string; caption: string }[];
};

export type MyProviderProfile = {
  id: number;
  kind: 'individual' | 'company';
  /** Logótipo da empresa (URL absoluto) ou null. */
  logo: string | null;
  display_name: string;
  bio: string;
  categories: string[];
  location: LatLng;
  address_text: string;
  radius_km: number;
  is_available: boolean;
  verification_status: 'pending' | 'verified' | 'rejected';
  is_verified: boolean;
  rating_avg: string;
  rating_count: number;
  jobs_completed: number;
};

export type RequestStatus = 'open' | 'assigned' | 'cancelled' | 'expired';

export type ServiceRequest = {
  id: number;
  client: PublicUser;
  category: string;
  category_detail: CategoryChild;
  title: string;
  description: string;
  location?: LatLng;
  address_text: string;
  desired_date: string | null;
  budget: string | null;
  status: RequestStatus;
  proposals_count: number;
  created_at: string;
  distance_km?: number | null;
  already_proposed?: boolean;
};

export type Proposal = {
  id: number;
  request: number;
  request_title: string;
  provider: ProviderCard;
  price: string;
  message: string;
  available_at: string | null;
  status: 'pending' | 'accepted' | 'rejected' | 'not_selected' | 'withdrawn';
  created_at: string;
};

export type JobStatus = 'requested' | 'accepted' | 'in_progress' | 'completed' | 'declined' | 'cancelled';
export type JobAction = 'accept' | 'decline' | 'start' | 'complete' | 'cancel' | 'review';

export type Review = {
  id: number;
  job: number;
  author: PublicUser;
  rating: number;
  comment: string;
  created_at: string;
};

export type Job = {
  id: number;
  status: JobStatus;
  client: PublicUser;
  provider: ProviderCard;
  category: CategoryChild;
  request: number | null;
  offer: number | null;
  description: string;
  address_text: string;
  scheduled_for: string | null;
  price: string | null;
  my_role: 'client' | 'provider';
  contact: { name: string; phone: string } | null;
  actions: JobAction[];
  my_review: Review | null;
  created_at: string;
};

export type Message = {
  id: number;
  conversation: number;
  sender: number | null;
  kind: 'text' | 'system';
  body: string;
  created_at: string;
  read_at: string | null;
};

export type Conversation = {
  id: number;
  other: PublicUser;
  role: 'client' | 'provider';
  request: number | null;
  request_title: string | null;
  job: number | null;
  last_message: Message | null;
  unread: number;
  last_message_at: string | null;
};
