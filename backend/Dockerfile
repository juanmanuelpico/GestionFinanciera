# syntax=docker/dockerfile:1
# Dos modos conviviendo en un mismo archivo:
#   - docker-compose local usa target: development (receta histórica de dev).
#   - Railway compila el target por defecto (última etapa: production).

# --- Desarrollo: full deps + start:dev (lo usa docker-compose) ---
FROM node:24-alpine AS development

RUN apk add --no-cache openssl

WORKDIR /app

COPY package*.json ./
RUN npm ci

COPY . .
RUN npx prisma generate

EXPOSE 3000

CMD ["npm", "run", "start:dev"]

# --- Build: compila TypeScript y genera el cliente de Prisma ---
FROM node:24-alpine AS build

RUN apk add --no-cache openssl

WORKDIR /app

COPY package*.json ./
RUN npm ci

# El schema primero: mejor cache de capas en rebuilds
COPY prisma ./prisma
RUN npx prisma generate

COPY . .
RUN npm run build

# --- Producción (Railway): runtime limpio sin devDependencies ---
FROM node:24-alpine AS production

RUN apk add --no-cache openssl

WORKDIR /app

COPY package*.json ./
RUN npm ci --omit=dev

# prisma CLI (migrate deploy) y tsx (db seed) son herramientas de arranque,
# no dependencias de la app. OJO: con NODE_ENV=production npm ignora
# silenciosamente `install --no-save`; se fuerza el install en development.
RUN NODE_ENV=development npm install --no-save prisma@^6.19.3 tsx@^4.23.15

ENV NODE_ENV=production

COPY --from=build /app/node_modules/.prisma ./node_modules/.prisma
COPY --from=build /app/dist ./dist
COPY prisma ./prisma
RUN npx prisma generate

EXPOSE 3000

# Migrar + crear/actualizar el admin (seed es un upsert idempotente) y arrancar.
CMD ["sh", "-c", "npx prisma migrate deploy && npx prisma db seed && node dist/main.js"]
