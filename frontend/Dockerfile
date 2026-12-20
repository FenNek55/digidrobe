# Stage 1: Build Vue 3 + Vuetify 3 SPA
FROM node:22-alpine AS builder

WORKDIR /app

# Copy manifest first to leverage Docker layer caching
COPY package.json ./
RUN npm install --no-audit --no-fund

# Copy source and build production bundle
COPY . .
RUN npm run build

# Stage 2: Serve static assets and proxy /api via Nginx
FROM nginx:1.27-alpine

# Remove default nginx site config
RUN rm -f /etc/nginx/conf.d/default.conf

COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=builder /app/dist /usr/share/nginx/html

EXPOSE 80

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD wget -qO- http://127.0.0.1/ >/dev/null 2>&1 || exit 1

CMD ["nginx", "-g", "daemon off;"]
