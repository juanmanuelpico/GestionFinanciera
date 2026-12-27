# syntax=docker/dockerfile:1
# Dos modos conviviendo en un mismo archivo:
#   - docker-compose local usa target: build (dev server de Vite en 5173).
#   - Railway compila el target por defecto (última etapa: nginx estático).

# --- Build: instala deps (incluye las de desarrollo, que necesita tsc/vite) ---
FROM node:24-alpine AS build

WORKDIR /app

COPY package*.json ./
RUN npm ci

COPY . .

# Vite hornea las VITE_* dentro del bundle EN build time.
# Railway inyecta las variables del servicio como build args solo si están
# declaradas con ARG acá (ver docs: "Using variables at build time").
# Si cambiás estos dominios, hay que redeployar (un restart no alcanza).
ARG VITE_API_URL
ARG VITE_CHATBOT_URL
ENV VITE_API_URL=$VITE_API_URL
ENV VITE_CHATBOT_URL=$VITE_CHATBOT_URL

RUN npm run build

EXPOSE 5173

CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]

# --- Producción (Railway): SPA estática servida por nginx ---
FROM nginx:1.29-alpine AS production

COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /app/dist /usr/share/nginx/html

EXPOSE 8080

CMD ["nginx", "-g", "daemon off;"]
