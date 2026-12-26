# Despliegue en Railway — Gestión Financiera

Topología espejo del desarrollo local: **4 servicios** en un mismo proyecto Railway.

| Servicio local (compose) | Servicio Railway | Imagen |
| --- | --- | --- |
| `db` (postgres:17) | **Postgres** (plugin) | nativo de Railway |
| `api` (NestJS :3000) | **backend** | `backend/Dockerfile.prod` |
| `web` (Vite dev :5173) | **frontend** | `frontend/Dockerfile.prod` (build estático + nginx) |
| `chatbot` (FastAPI :8100) | **chatbot** | `chatbot/Dockerfile` (proveedor LLM: **groq**) |

`docker-compose.yml` queda solo para desarrollo local; los `Dockerfile` de
desarrollo no se tocan (S2). Railway construye cada servicio desde su
*Root Directory* con el Dockerfile indicado vía variable
`RAILWAY_DOCKERFILE_PATH`.

---

## 0. Pre-requisitos (antes de tocar Railway)

1. **Rotar el token de GitHub**: el remote tiene un PAT embebido en la URL
   (`git remote -v` lo muestra). Revocalo en GitHub → Settings → Developer
   settings → Personal access tokens, y reconectá (SSH o credential helper).
   Conectá Railway al repo con la **app de GitHub de Railway**, nunca con tokens
   en la URL remota.
2. Cuenta Railway con plan **Hobby** (los 4 servicios + Postgres + volumen no
   entran en el trial).
3. **API key de Groq** para el chatbot (no hay Ollama en Railway).
4. Los documentos RAG (`.md`) deben estar commiteados en `chatbot/docs/`
   (hoy `chatbot/data/` está gitignored; la base vectorial se reconstruye).
5. Generá secretos nuevos (no reutilices los de `env.example`):
   ```bash
   openssl rand -hex 32   # JWT_ACCESS_SECRET
   openssl rand -hex 32   # JWT_REFRESH_SECRET
   ```

## 1. Crear el proyecto y conectar el repo

Railway → New Project → **Deploy from GitHub repo** → rama `main`.
No uses "import docker-compose": el compose es de desarrollo (volumes, hot
reload, puertos host).

## 2. Servicio `Postgres`

`+ → Database → PostgreSQL`. Sin dominio público (siempre privado). Anotá que
Railway genera `DATABASE_URL`/`POSTGRES_URL` en sus variables.

## 3. Servicio `backend`

New Service → from GitHub repo, **Root Directory: `backend/`**.

Variables:

| Variable | Valor |
| --- | --- |
| `RAILWAY_DOCKERFILE_PATH` | `Dockerfile.prod` |
| `NODE_ENV` | `production` |
| `DATABASE_URL` | `${{Postgres.DATABASE_URL}}` |
| `JWT_ACCESS_SECRET` | secreto nuevo (≥32 chars) |
| `JWT_REFRESH_SECRET` | secreto nuevo (≥32 chars) |
| `JWT_ACCESS_EXPIRES_IN` | `15m` |
| `JWT_REFRESH_EXPIRES_IN` | `7d` |
| `CORS_ORIGIN` | `https://${{frontend.RAILWAY_PUBLIC_DOMAIN}}` |
| `ADMIN_EMAIL` | correo real del admin |
| `ADMIN_PASSWORD` | contraseña fuerte (el seed la upsertea) |
| `ADMIN_NAME` | nombre del admin |

- `PORT`: no la definas; Railway la inyecta y el backend ya la lee.
- **Networking** → Generate Domain.
- **Healthcheck**: ruta `/api/health`, puerto `$PORT`.
- El CMD de la imagen ya hace `prisma migrate deploy && prisma db seed &&
  node dist/main` (el seed es un upsert del admin: idempotente).

## 4. Servicio `frontend`

New Service → from GitHub repo, **Root Directory: `frontend/`**.

Variables (se hornean **en el build**; por eso el Dockerfile las declara `ARG`):

| Variable | Valor |
| --- | --- |
| `RAILWAY_DOCKERFILE_PATH` | `Dockerfile.prod` |
| `VITE_API_URL` | `https://${{backend.RAILWAY_PUBLIC_DOMAIN}}/api` |
| `VITE_CHATBOT_URL` | `https://${{chatbot.RAILWAY_PUBLIC_DOMAIN}}` |
| `PORT` | `80` |

- **Networking** → Generate Domain; puerto interno `80`.
- **Healthcheck**: `/healthz`.
- nginx sirve el build de Vite con fallback SPA (`try_files → /index.html`).
- ⚠️ Si después cambiás un dominio del backend, hay que **re-deployar el
  frontend** (los `VITE_*` van dentro del bundle).
- ⚠️ Las referencias a `chatbot.RAILWAY_PUBLIC_DOMAIN` exigen que el servicio
  chatbot exista primero; si aún no lo creaste, temporales con cualquier URL y
  corregí antes del deploy final.

## 5. Servicio `chatbot`

New Service → from GitHub repo, **Root Directory: `chatbot/`**.
Usa el `Dockerfile` actual (uvicorn sin `--reload`), sin `RAILWAY_DOCKERFILE_PATH`.

Variables:

| Variable | Valor |
| --- | --- |
| `LLM_PROVIDER` | `groq` |
| `LLM_MODEL` | `openai/gpt-oss-20b` (proveedor con tool calling) |
| `GROQ_API_KEY` | tu key (usá **Seal** para ocultarla) |
| `BACKEND_API_URL` | `http://backend.railway.internal:8080/api` |
| `CORS_ORIGIN` | `https://${{frontend.RAILWAY_PUBLIC_DOMAIN}}` |

- **Networking** → Generate Domain; puerto interno `8100`.
- **Healthcheck**: `/health`.
- **Volumen**: Settings → Volumes → montar en `/app/data` (persiste ChromaDB).
- **Start Command** (Settings → Deploy): re-ingesta los docs y arranca:
  ```
  sh -c 'if ls docs/*.md >/dev/null 2>&1; then python scripts/ingest.py docs; fi && uvicorn app.main:app --host 0.0.0.0 --port 8100'
  ```
- Nota: la imagen pesa ~2 GB (sentence-transformers/torch); el primer build es
  lento. Si querés evitar la descarga del modelo de embeddings al primer chat,
  agregá al `Dockerfile` (antes del `CMD`):
  ```dockerfile
  RUN python -c "from app.core.embeddings import get_embeddings; get_embeddings()"
  ```

`BACKEND_API_URL` usa la red privada de Railway (`.railway.internal`), puerto
interno del backend (8080 por defecto; si fijaste otro en su configuración,
usalo).

## 6. Orden de despliegue

1. **Postgres** → que quede healthy.
2. **backend** → deploy (corre migraciones + seed). Verificá
   `https://<dominio-backend>/api/health`.
3. **chatbot** → deploy (primera ingesta si hay docs). Verificá
   `https://<dominio-chatbot>/health`.
4. **frontend** → deploy (hornea las URLs de los pasos 2 y 3).

## 7. Checklist de verificación E2E

- [ ] `GET https://<backend>/api/health` → OK
- [ ] Login con `ADMIN_EMAIL` en `https://<frontend>` → entra al dashboard
- [ ] Refrescá la página en una ruta profunda (ej. `/settings`) → no da 404
- [ ] Esperá a que venza el access token (o cerrá/sesión) → la sesión se
      **renova sola** (esto prueba la cookie `SameSite=None` cross-domain)
- [ ] Chat: pregunta algo que use tools ("¿cuánto gasté este mes?") → el
      chatbot responde consultando la API del backend en tu nombre
- [ ] Si hay docs en `chatbot/docs/`: pregunta algo RAG → cita el documento

## 8. Diferencias locales ↔ Railway (por diseño)

| Local | Railway |
| --- | --- |
| Frontend: `vite dev` con HMR | Build estático + nginx (sin HMR) |
| Backend: `start:dev` watch | `node dist/main` |
| LLM: Ollama local | Groq cloud |
| Postgres: host:5433 | privado, solo red interna |
| Cookie refresh: `SameSite=Lax` | `SameSite=None; Secure` (producción) |

## 9. Troubleshooting rápido

- **Login funciona pero la sesión se cae al renovar** → revisá que
  `NODE_ENV=production` en el backend (activa `SameSite=None`) y que ambos
  dominios sean HTTPS.
- **`VITE_API_URL no está definida` en el navegador** → la variable no estaba
  declarada como `ARG`/llegó vacía al build; re-deployá el frontend.
- **CORS 403 en `/api/auth/*`** → `CORS_ORIGIN` del backend debe ser
  exactamente el dominio público del frontend (con `https://`, sin `/`).
- **Chatbot 401 en tools** → el Bearer lo manda el navegador desde el
  frontend; verificá que el usuario tenga sesión activa.
- **El chatbot "olvida" el RAG tras redeploy** → asegurate de que el volumen
  esté montado en `/app/data` y de que `chatbot/docs/` tenga los `.md`.
