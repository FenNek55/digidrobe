# Digidrobe

A self-hosted, local-network digital wardrobe and AI virtual stylist built for Raspberry Pi.

Catalogue your clothes with photos and metadata, browse and filter your wardrobe from any device on your home Wi-Fi, upload your physique photo, and tap the floating AI button in the bottom-right corner to generate tailored outfit proposals **plus** an AI virtual try-on preview powered by Google AI Studio.

---

## Architecture

```
Browser / Phone (Home LAN)
         │
         ▼  https://<pi-ip>  (HTTP :80 redirects to HTTPS :443)
┌─────────────────────────────┐
│  frontend (Nginx + Vue 3 /  │  ← Static SPA + self-hosted MDI icons
│  Vuetify 3)                 │  ← Same-origin reverse proxy for /api/
└─────────────┬───────────────┘
              │ internal Docker network
              ▼
┌─────────────────────────────┐
│  backend (FastAPI +         │  ← DB-backed HttpOnly sessions + CSRF
│  SQLAlchemy 2 + Pillow)     │  ← Argon2id passwords, EXIF stripping
│                             │  ← Google Gen AI SDK (gemini-2.5-flash*)
└─────────────┬───────────────┘
              │
              ▼
    /root/digidrobe/data/     ← Bind-mounted host volume
      ├── certs/                 (Persistent TLS cert & key for HTTPS)
      ├── db/digidrobe.db        (SQLite WAL mode, foreign keys ON)
      ├── uploads/wardrobe/      (Cleaned JPEG photos, UUID names)
      ├── uploads/physique/      (Private physique reference photo)
      └── generated/             (AI virtual try-on PNG previews)
```

---

## Features

- **Digital Wardrobe CRUD**: Upload clothing photos (with drag-and-drop or mobile camera), track name, category, color, season, occasion, brand, size, notes, and favorites.
- **Fast Filtering & Sorting**: Filter by search text, category, color, season, occasion, and favorites; sort by newest, oldest, or name.
- **Multi-user Local Accounts**: Designed for 2–5 household users with strictly isolated wardrobes, physique photos, and AI outfits.
- **Physique Reference Photo**: Upload, replace, or delete your private reference photo used for virtual try-ons.
- **Floating AI Stylist (bottom-right corner)**: Describe the outfit you want (e.g., *"Smart-casual coffee date on a cool autumn afternoon"*). Digidrobe uses Google AI Studio to:
  1. Select matching pieces exclusively from **your** wardrobe and write styling notes.
  2. Generate a virtual try-on preview image combining your physique photo with the chosen garments.
- **Saved Outfits History**: Browse and manage previously generated outfits.
- **Light & Dark Theme**: Clean minimalist UI with offline self-hosted icons.

---

## Quick Start (Raspberry Pi)

### Prerequisites
- Raspberry Pi (64-bit OS recommended; `linux/arm64` compatible) with Docker and Docker Compose v2 installed.
- A [Google AI Studio](https://aistudio.google.com/) API key.

### 1. Clone / copy the project & create `.env`

```bash
cd /root/digidrobe   # or wherever you placed this repository
cp .env.example .env
nano .env
```

Set at minimum:
```env
GEMINI_API_KEY=your_real_google_ai_studio_key
```

Optional but recommended:
- `HOST_DATA_DIR=/root/digidrobe/data` — where SQLite and all images are stored on the Pi.
- `APP_BIND_HOST=<your-pi-lan-ip>` — bind strictly to your LAN interface.
- `REGISTRATION_INVITE_CODE=<secret>` — require an invite code to create accounts.

### 2. Build & start with Docker Compose

```bash
docker compose up -d --build
```

The app will be available on your local network at:
```
https://<raspberry-pi-ip>
```
Visiting `http://<raspberry-pi-ip>` (port `80`) automatically redirects to HTTPS (port `443`). On first startup, Digidrobe generates a persistent self-signed ECDSA TLS certificate in `/root/digidrobe/data/certs/` using the SANs from `TLS_SAN_IPS` and `TLS_SAN_DOMAINS`. You can accept the browser warning once on your devices — or replace `server.crt` / `server.key` with locally trusted `mkcert` certificates for zero browser warnings.

First build on a Raspberry Pi takes a few minutes while Python wheels and the Vite frontend compile. Subsequent starts are fast.

### 3. Lock down registration (recommended)

After creating accounts for everyone in your household (2–5 users), edit `.env`:
```env
ALLOW_REGISTRATION=false
```
Then apply:
```bash
docker compose up -d backend
```

### Useful commands

```bash
# View logs
docker compose logs -f

# Stop services
docker compose down

# Back up your database and images
tar -czf digidrobe-backup-$(date +%F).tar.gz /root/digidrobe/data
```

---

## Security & Privacy Notes

Even though Digidrobe is intended strictly for a trusted local network:

- **Do NOT port-forward** ports `80` or `443` to the public internet or expose the Pi directly.
- **Backend is not exposed** to the host — only Nginx listens on `APP_HTTP_PORT` (`80`, redirects to HTTPS) and `APP_HTTPS_PORT` (`443`).
- **HTTPS Enforced**: All HTTP traffic redirects `301` to HTTPS with HSTS enabled and `COOKIE_SECURE=true` by default.
- **Auth & Sessions**: Argon2id password hashing; opaque random session tokens stored as SHA-256 hashes in SQLite (`HttpOnly`, `Secure`, `SameSite=Lax` cookies).
- **CSRF Protection**: Per-session CSRF tokens verified in constant time (`X-CSRF-Token`) on all state-changing requests.
- **Strict Ownership Isolation**: Every wardrobe item, physique photo, outfit, and file download verifies ownership against the authenticated user.
- **Safe File Handling**: All uploaded images are decoded and re-encoded via Pillow (rejecting spoofed/corrupt files, enforcing size & pixel limits, and stripping EXIF/GPS metadata), saved under UUID filenames, and resolved safely against `DATA_DIR` to prevent path traversal.
- **Rate Limiting**: Built-in sliding-window limits on auth endpoints and AI generation endpoints.
- **Secrets Management**: All keys and settings live in `.env` (git-ignored). The Gemini API key is never sent to the frontend.
- **Content Security Policy & Security Headers**: Configured in Nginx (`nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: same-origin`, strict CSP).
- **Note on AI Privacy**: When you request an outfit suggestion with a virtual try-on preview, your selected garment photos and physique photo are sent to the Google AI Studio API over HTTPS to generate the preview, then discarded from the request.

---

## Project Structure

```
digidrobe/
├── .env.example
├── .gitignore
├── docker-compose.yml
├── README.md
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── app/
│       ├── main.py
│       ├── core/        # config, constants, database, security, deps
│       ├── models/      # SQLAlchemy ORM models
│       ├── schemas/     # Pydantic v2 request/response schemas
│       ├── services/    # image storage & Google AI Studio stylist
│       └── routers/     # auth, profile, wardrobe, ai, files
└── frontend/
    ├── Dockerfile
    ├── nginx.conf
    ├── package.json
    ├── vite.config.js
    ├── index.html
    └── src/
        ├── api/         # Axios client with CSRF interceptor
        ├── constants/   # Shared wardrobe categories, colors, seasons
        ├── router/      # Vue Router with auth guards
        ├── stores/      # Pinia stores (auth, wardrobe, ai, ui)
        ├── components/  # Navbar, filters, cards, dialogs, AI FAB
        ├── views/       # Login, Home, Physique, Outfits
        └── styles/
```
