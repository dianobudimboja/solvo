# Solvo

> Diz o que precisas. O Solvo resolve.

Plataforma angolana que liga quem precisa de um serviço a quem o sabe fazer, sejam prestadores individuais ou empresas. Há dois caminhos para contratar:

1. **Procurar:** o cliente pesquisa prestadores verificados por categoria e distância, e contrata directamente.
2. **Publicar:** o cliente publica o que precisa e os prestadores da zona respondem com propostas.

Os dois caminhos acabam no mesmo ciclo: **pedido → aceite → em curso → concluído → avaliação mútua**.

Este repositório tem o MVP: a API (`backend/`) e a app móvel (`mobile/`). Produto, arquitectura e roadmap estão no *Documento de Produto*. Cores, tipografia e logótipo estão na *Identidade Visual*. Uma organização **Cientificando**.

---

## Arquitectura

```
mobile/   App Expo (React Native + TypeScript, Expo Router, TanStack Query)
backend/  Django 5.1 + DRF + PostGIS + Channels (WebSocket)
          apps/accounts      Contas por telefone + OTP por SMS, JWT
          apps/catalog       20 áreas, 154 serviços (seed editável no admin)
          apps/providers     Perfis de prestador, ofertas, portefólio, pesquisa geográfica
          apps/marketplace   Pedidos, propostas, serviços (jobs), avaliações
          apps/chat          Conversas, mensagens, WebSocket, máscara de telefones
          apps/moderation    Denúncias e suspensão de contas
```

### Decisões que importam

- **PostGIS com `geography`:** as distâncias saem em metros reais e a pesquisa usa índice espacial (GiST). Um prestador só aparece a um cliente se a distância entre os dois couber **no raio do prestador** e **no raio da pesquisa**.
- **Uma vertical cobre os seus serviços:** quem escolhe "Beleza ao domicílio" aparece em manicure, cabeleireiro, tranças, etc.
- **Contacto protegido:** o telefone de cada lado só fica visível depois do aceite. Antes disso, os números escritos no chat aparecem escondidos. Isto protege os dois lados e mantém o serviço registado (e avaliável) na plataforma.
- **Verificação manual:** só prestadores verificados (BI e selfie, aprovados no admin) aparecem na pesquisa e podem enviar propostas. Desliga-se com `PROVIDER_REQUIRE_VERIFICATION=False`.
- **Regras num só sítio:** todas as transições de estado estão em `apps/marketplace/services.py`, testadas sem HTTP. As views só validam a entrada e chamam os serviços.
- **OTP seguro:** guarda-se apenas o hash HMAC do código. Cada código expira em 5 minutos e aceita no máximo 5 tentativas. Cada número pode pedir até 3 códigos a cada 10 minutos. O limite por IP é generoso, porque muitos clientes em Angola partilham o IP da operadora (CGNAT).

---

## Correr localmente

### Opção A: Docker (mais simples)

```bash
docker compose up --build
```

Este comando arranca o PostGIS, o Redis e a API em `http://localhost:8000`, já com as categorias e 15 prestadores de demonstração em Talatona, Morro Bento, Benfica e Camama. Os códigos SMS aparecem no log do contentor `backend`.

### Opção B: sem Docker

Precisas de PostgreSQL com PostGIS e de GDAL (`sudo apt install postgresql-16-postgis-3 gdal-bin` no Ubuntu).

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env                    # ajusta DATABASE_URL se for preciso
createdb solvo && psql solvo -c "CREATE EXTENSION postgis;"
python manage.py migrate
python manage.py seed_categories
python manage.py seed_demo              # só com DEBUG=True
python manage.py createsuperuser        # pede o telefone e a palavra-passe do admin
daphne -b 0.0.0.0 -p 8000 config.asgi:application
```

- Documentação da API (Swagger): <http://localhost:8000/api/docs/>
- Admin (verificação de prestadores, denúncias): <http://localhost:8000/admin/>

### App móvel

```bash
cd mobile
npm install
cp .env.example .env    # EXPO_PUBLIC_API_URL: 10.0.2.2 no emulador Android, IP da rede num telemóvel
npx expo start
```

A app usa módulos nativos (localização, câmara, armazenamento seguro), por isso precisa de uma *development build* (`npx expo run:android`) ou de `eas build --profile development`. Para entrar como prestador de demonstração, usa o número `999 000 000` (Joana Nails). O código chega pelo log da API.

---

## Testes

```bash
cd backend && pytest            # 45 testes sobre PostGIS real
cd mobile && npx tsc --noEmit   # verificação de tipos
```

Os testes do backend cobrem:

- normalização de telefones;
- OTP: hash, expiração, limite de tentativas e limite de pedidos;
- pesquisa por raio, por categoria e por avaliação;
- prestadores não verificados escondidos;
- fluxo completo: proposta → aceite → contacto → concluído → avaliações e média;
- contratação directa;
- cancelamentos que reabrem o pedido;
- permissões;
- chat: máscara de telefones antes do aceite, mensagens não lidas e WebSocket com JWT.

O CI (GitHub Actions) corre ruff, migrações pendentes, pytest e `tsc` em cada push.

---

## API, resumo

| Método | Endpoint | O que faz |
| --- | --- | --- |
| POST | `/api/v1/auth/otp/request/` | Envia o código por SMS |
| POST | `/api/v1/auth/otp/verify/` | Confirma o código; devolve JWT (cria a conta se não existir) |
| GET/PATCH | `/api/v1/me/` | A minha conta |
| PUT/DELETE | `/api/v1/me/avatar/` | Foto de perfil (multipart `image`; recortada 512×512, sem EXIF) |
| GET | `/api/v1/categories/` | Verticais e serviços |
| GET | `/api/v1/providers/?lat=&lng=&category=&q=&order=` | Pesquisa geográfica |
| GET | `/api/v1/providers/{id}/` · `/reviews/` | Perfil público e avaliações |
| GET/POST/PATCH | `/api/v1/providers/me/` | Tornar-me prestador / gerir o perfil (inclui BI e selfie) |
| PUT/DELETE | `/api/v1/providers/me/logo/` | Logótipo da empresa (só `kind=company`; encaixado sem cortar) |
| CRUD | `/api/v1/providers/me/offers/` · `/photos/` | Serviços oferecidos e portefólio |
| GET/POST | `/api/v1/requests/` · `/{id}/cancel/` · `/{id}/proposals/` | Pedidos do cliente |
| GET | `/api/v1/requests/nearby/` · POST `/{id}/propose/` | Feed do prestador e envio de proposta |
| POST | `/api/v1/proposals/{id}/accept/` · `/reject/` · `/withdraw/` | Decidir propostas |
| GET/POST | `/api/v1/jobs/` | Os meus serviços; contratação directa |
| POST | `/api/v1/jobs/{id}/accept/` · `/decline/` · `/start/` · `/complete/` · `/cancel/` · `/review/` | Ciclo do serviço |
| GET/POST | `/api/v1/conversations/{id}/messages/?after=` | Chat (também por `ws://…/ws/chat/{id}/?token=`) |
| POST | `/api/v1/reports/` | Denunciar um utilizador |

---

## Antes de produção

- [ ] Integrar um fornecedor de SMS real (subclasse de `BaseSMSBackend` em `apps/accounts/sms.py`).
- [ ] Guardar ficheiros num armazenamento S3-compatível (BI, selfies e portefólio não podem ficar no disco do servidor).
- [ ] Notificações push (Expo Push) para novas propostas, aceites e mensagens.
- [ ] Rever os requisitos da Lei n.º 22/11 de Protecção de Dados Pessoais e da APD para os documentos de identificação.
- [ ] Pagamentos na app via Multicaixa Express (fase 2 do roadmap).
- [ ] Termos de utilização e política de privacidade.

## Mapas

A app usa `react-native-maps` (incluído no Expo Go): Apple Maps no iOS, Google Maps no Android.
Só as **empresas** mostram o ponto exacto no perfil público (`map_location`); prestadores
individuais mostram apenas a zona e a distância. Para um build Android próprio (EAS), é
preciso uma chave da Google Maps SDK em `app.json` (`android.config.googleMaps.apiKey`).

## Verificar prestadores

Um prestador só aparece nas pesquisas depois de verificado (`PROVIDER_REQUIRE_VERIFICATION=True`).
Em desenvolvimento:

```bash
docker compose exec backend python manage.py verify_provider --list        # pendentes
docker compose exec backend python manage.py verify_provider 923456789     # aprovar
docker compose exec backend python manage.py verify_provider 923456789 --reject
```

Em produção, a equipa aprova no admin (`/admin/` → Prestadores → acção "Aprovar verificação"),
depois de ver o BI e a selfie.

## Notificações

- `GET /api/v1/me/badges/` → `{notifications, messages, requests, work}` (contadores dos
  separadores e do sino); `POST` com `{"tab": "work"}` marca "Trabalho" como visto.
- `GET /api/v1/notifications/`, `POST /notifications/{id}/read/`, `POST /notifications/read-all/`.
- Criadas em `apps/notifications/services.py`, na mesma transacção do acontecimento
  (proposta recebida/aceite/recusada, pedido directo, serviço aceite/iniciado/concluído/
  cancelado, avaliação, verificação).
- A app pergunta pelos contadores de 15 em 15 s e ao voltar ao primeiro plano.
  **Avisos com a app fechada (push)** ficam para o build próprio: `expo-notifications` +
  token Expo guardado no utilizador e enviado a partir destes mesmos serviços.

## Produção

| Peça | Serviço | Plano | Notas |
|---|---|---|---|
| API (Django + Daphne) | Render, `render.yaml` | Free | Adormece após 15 min sem tráfego → `keep-alive.yml` faz ping de 10 em 10 min |
| Base de dados | Supabase Postgres + PostGIS | Free | 500 MB; pausa após 7 dias sem actividade (o ping evita) |
| Fotos e documentos | Supabase Storage (S3) | Free | 1 GB; `solvo-public` (fotos) e `solvo-private` (BI/selfie, URLs assinados) |
| SMS (OTP) | KambaSMS | Pré-pago | O OTP é nosso; a KambaSMS só transporta o SMS |
| App Android | EAS Build | Free | `preview` = APK por link; `production` = AAB para a Play Store |

### 1. Supabase
1. Novo projecto (região **eu-central-1 / Frankfurt**, perto do Render).
2. SQL Editor: `create extension if not exists postgis; create extension if not exists unaccent;`
3. Storage → criar buckets `solvo-public` (**Public**) e `solvo-private` (**privado**).
4. Storage → S3 Configuration → criar *access key* (guarda o ID e o segredo).
5. Database → Connect → *Session pooler* (porta 5432): copiar o URL e trocar
   `postgresql://` por `postgis://`.

### Login por email (grátis)
Além do SMS, o Solvo aceita entrada por **email + código** (`POST /auth/otp/request/` e
`/auth/otp/verify/` com `{"email": ...}` em vez de `{"phone": ...}`). Usa a API da
[Brevo](https://www.brevo.com) (300 emails/dia grátis) porque o plano gratuito do Render
bloqueia SMTP. Em Brevo: criar conta → *Senders, Domains & Dedicated IPs* → validar o
email remetente → *SMTP & API* → criar chave API. No Render: `OTP_EMAIL_BACKEND`,
`BREVO_API_KEY`, `BREVO_SENDER_EMAIL`. Contas por email guardam um `contact_phone`
(não verificado) para o botão "Ligar"; o telefone de login só muda por código.

### 2. Render
New → Blueprint → este repositório. Preencher os segredos pedidos (`DATABASE_URL`,
`KAMBASMS_*`, `BREVO_*`, `OTP_FIXED_CODES`, `AWS_*`). No arranque, `start.sh` aplica as migrações e
cria o catálogo. O plano gratuito do Render não tem Shell, por isso o
primeiro administrador cria-se no arranque: em Environment, definir
`DJANGO_SUPERUSER_PHONE` (o teu número) e `DJANGO_SUPERUSER_PASSWORD`
(12+ caracteres) e guardar. O `ensure_admin` é idempotente e nunca muda a
senha de um admin existente; depois do primeiro arranque podes apagar a
variável da senha.

### 3. Keep-alive
Já activo: `.github/workflows/keep-alive.yml` faz ping a
`https://solvo-api-ecpj.onrender.com/health/` de 10 em 10 min. Para apontar
para outro URL: GitHub → Settings → Secrets and variables → Actions →
**Variables** → `SOLVO_API_URL`.

### 4. App (EAS)
```bash
cd mobile
npx eas-cli@latest login
npx eas-cli@latest init                       # liga o projecto à tua conta Expo
npx eas-cli@latest build -p android --profile preview      # APK para testar (link)
npx eas-cli@latest build -p android --profile production   # AAB para a Play Store
npx eas-cli@latest submit -p android --profile production  # envia para "Teste interno"
```
- O URL da API está em `eas.json` (`EXPO_PUBLIC_API_URL`). Se o Render der outro nome ao
  serviço, actualizar lá e em `ALLOWED_HOSTS`/`CSRF_TRUSTED_ORIGINS`.
- Mapa no Android: criar uma chave *Maps SDK for Android* no Google Cloud e guardá-la no
  EAS como variável `GOOGLE_MAPS_ANDROID_API_KEY` (visibilidade *Secret*). Sem chave, a app
  mostra um cartão "Abrir no mapa" em vez do mapa.
- Revisão da Google Play: indicar o número de `OTP_FIXED_CODES` e o código em
  *App access* na Play Console.
