# ==============================================================================
# STAGE 1: Compilación de la SPA React con Node.js
# ==============================================================================
FROM node:20-alpine AS builder

WORKDIR /app

# Copia de manifiestos e instalación limpia de dependencias
COPY package*.json ./
RUN npm ci --prefer-offline --no-audit

# Copia del código fuente y compilación de producción
COPY . .

ARG VITE_API_URL
ENV VITE_API_URL=$VITE_API_URL

RUN npm run build

# ==============================================================================
# STAGE 2: Servidor Nginx ultra-ligero para servir los estáticos compilados
# ==============================================================================
FROM nginx:alpine AS runner

# Copia de la plantilla de configuración de Nginx con fallback para React Router
COPY nginx.conf /etc/nginx/templates/default.conf.template

# Copia de los artefactos de la compilación
COPY --from=builder /app/dist /usr/share/nginx/html

# Puerto por defecto (80 para local/Docker Compose; Railway inyecta $PORT dinámico)
ENV PORT=80

EXPOSE 80

# Comprobación de estado del contenedor
HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
    CMD wget --quiet --tries=1 --spider http://127.0.0.1:${PORT}/ || exit 1

# Procesamiento de variables en la plantilla y arranque de Nginx en primer plano
CMD ["/bin/sh", "-c", "envsubst '$PORT' < /etc/nginx/templates/default.conf.template > /etc/nginx/conf.d/default.conf && exec nginx -g 'daemon off;'"]
