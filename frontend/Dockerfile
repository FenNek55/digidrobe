# Stage 1: Build Vue 3 + Vuetify 3 SPA
FROM node:22-alpine AS builder

WORKDIR /app

# Copy manifest first to leverage Docker layer caching
COPY package.json ./
RUN npm install --no-audit --no-fund

# Copy source and build production bundle
COPY . .
RUN npm run build

# Stage 2: Serve static assets over HTTPS (redirecting HTTP -> HTTPS) and proxy /api via Nginx
FROM nginx:1.27-alpine

# Install openssl for automatic local TLS certificate generation
RUN apk add --no-cache openssl

# Remove default nginx site config and create snippets directory
RUN rm -f /etc/nginx/conf.d/default.conf && mkdir -p /etc/nginx/snippets

COPY nginx-snippets/ /etc/nginx/snippets/
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY docker-entrypoint.d/10-generate-cert.sh /docker-entrypoint.d/10-generate-cert.sh
COPY docker-entrypoint.d/15-configure-hosts.sh /docker-entrypoint.d/15-configure-hosts.sh
RUN chmod +x /docker-entrypoint.d/10-generate-cert.sh /docker-entrypoint.d/15-configure-hosts.sh

COPY --from=builder /app/dist /usr/share/nginx/html

EXPOSE 80 443

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD wget --no-check-certificate --header="Host: localhost" -qO- https://127.0.0.1/ >/dev/null 2>&1 || exit 1

CMD ["nginx", "-g", "daemon off;"]
