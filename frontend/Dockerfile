# --- Build stage ---
FROM node:20-alpine AS builder

ARG VITE_API_BASE_URL=
ENV VITE_API_BASE_URL=$VITE_API_BASE_URL

# Not /app: the Mini App's page lives at app/index.html, and with the project
# root at /app its absolute path would collide with the landing page's
# /app/index.html inside Vite, silently dropping the landing build.
WORKDIR /workspace

COPY package.json package-lock.json ./
RUN npm ci

COPY . .
RUN npm run build

# --- Serve stage ---
FROM nginx:alpine

COPY --from=builder /workspace/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
