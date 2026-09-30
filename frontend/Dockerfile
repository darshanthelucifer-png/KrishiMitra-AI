# ==============================================================================
# Stage 1: Build Stage (Vite + TypeScript compilation)
# ==============================================================================
FROM node:20-alpine AS builder

WORKDIR /app

# Install dependencies using clean install
COPY package.json package-lock.json ./
RUN npm ci

# Copy source code and build production assets
COPY . .
RUN npm run build

# ==============================================================================
# Stage 2: Production Nginx Server (Lightweight Alpine image)
# ==============================================================================
FROM nginx:1.27-alpine AS runner

LABEL maintainer="AgriSaarthi AI Team" \
      description="AgriSaarthi AI Production Frontend Web Server" \
      version="1.0.0"

# Remove default Nginx welcome page
RUN rm -rf /usr/share/nginx/html/*

# Copy custom Nginx configuration for SPA routing & reverse proxy
COPY nginx.conf /etc/nginx/conf.d/default.conf

# Copy compiled static assets from builder stage
COPY --from=builder /app/dist /usr/share/nginx/html

EXPOSE 80

# Health check using the /healthz endpoint defined in nginx.conf
HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
    CMD wget -q --spider http://localhost:80/healthz || exit 1

CMD ["nginx", "-g", "daemon off;"]
