# Railway deploy prep — Gestión Financiera

Objetivo: preparar el repo para desplegar en Railway con 4 servicios espejo del compose local
(Postgres, backend NestJS, frontend Vite/nginx, chatbot FastAPI+Groq), con imágenes de producción.
Rama: (sin rama nueva a pedido del usuario; commits quedan en el usuario).
Estrategia de entrega: single-slice (un solo PR/entrega de artefactos de deploy). Test runner: vitest (backend), pytest (chatbot).

## Specs

S1. 4 servicios en Railway replicando la topología local: base de datos, backend, frontend y
    chatbot con GROQ, cada uno como servicio independiente (decisión del usuario 2026-12-08).
S2. Los Dockerfiles de desarrollo no se rompen: `docker compose up` local sigue igual.
    Producción usa archivos separados (`Dockerfile.prod`) vía `RAILWAY_DOCKERFILE_PATH`.
S3. El login/refresh debe funcionar cross-domain en Railway: la cookie `refresh_token` pasa a
    `SameSite=None; Secure` cuando `NODE_ENV=production`, y sigue `lax` en desarrollo.
S4. El frontend se sirve como build estático con nginx, con fallback SPA
    (`try_files ... /index.html`) y `VITE_API_URL`/`VITE_CHATBOT_URL` horneados en el build vía ARG.
S5. El backend de producción corre al arrancar: `prisma migrate deploy && prisma db seed && node dist/main`
    (el seed es upsert → idempotente, verificado).
S6. `scripts/ingest.py` debe aceptar una carpeta o varios archivos (hoy solo un `.md`), para poder
    re-ingestar `chatbot/docs/` en cada arranque sobre el volumen de Railway; los IDs de chunks son
    determinísticos por contenido.
S7. Documentación de despliegue en `docs/deploy-railway.md` (en español): variables por servicio,
    healthchecks, volumen, orden de despliegue y pre-requisitos (rotación del token de GitHub).

## Tasks

| ID | Spec | Route | Status | Commit/evidencia |
|----|------|-------|--------|------------------|
| T1 | S3   | inline (vitest RED→GREEN) | ✅ | RED: import inexistente → 3/3 GREEN (`auth-cookies.spec.ts`); suite completa 194/194; lint 0 |
| T2 | S4,S2 | inline | ✅ | `frontend/Dockerfile.prod` + `nginx.conf.template` (ARG VITE_* + envsubst ${PORT}); build real con env inyectada: ✓ 2.27s; suite 110/110; typecheck ok |
| T3 | S5,S2 | inline | ✅ | `backend/Dockerfile.prod` multi-stage + CMD migrate/seed/start; `.dockerignore`s restaurando entradas previas |
| T4 | S6   | inline (pytest RED→GREEN) | ✅ | RED: ImportError → 5/5 GREEN; suite chatbot completa 45/45 |
| T5 | S7   | inline | ✅ | `docs/deploy-railway.md` + sección en README; `chatbot/docs/LEEME.txt` (no .md para no ingesterse) |
| T6 | todas | verificación | ✅ con nota | Docker Desktop caído en el host: `docker build` de las 3 imágenes queda como verificación del usuario; typecheck backend falla solo en specs debts/reports preexistentes en la base (archivos no tocados) |

## Log

L1. (2026-12-07, verbatim) "Quiero subir esta aplicacion a Railway. Que debo preparar para hacerlo? Detallame un paso a paso y que deberìa configurar"
L2. (2026-12-08, verbatim) "Necesito que el despliegue el Railway funciona tal cuál como a nivel local. Por lo tanto en Railway debe existir un servicio para la base de datos, otro servicio para el backend, otro servicio para el frontend y otro servicio para el chatbot con GROQ. Por lo tanto es necesario preparar todo el proyecto para su despliegue"
L3. (2026-12-08) "Ejecutar plan". Se ejecuta el plan aprobado de Opción B (4 servicios). Docker Desktop no está corriendo en el host: la validación de `docker build` queda como verificación del usuario post-cambio; localmente se validan typecheck, tests y builds de Node/Python.
L4. Convención del proyecto ("No commitear sin pedido explícito") gana sobre los work-unit commits de ODD: se entregan los cambios sin commitear.
L5. (2026-12-08) Implementación completa. Hallazgo: `backend/.dockerignore` y `frontend/.dockerignore` ya existían (los globs de archivos ocultos no los listaban); se restauró la línea `.gitignore` que faltaba tras el overwrite. Docs RAG: `chatbot/data/` estaba vacío localmente → la carpeta nueva es `chatbot/docs/` con `LEEME.txt` (extensión no-.md a propósito para que no se ingiera). Pendiente del usuario: levantar Docker y probar `docker build -f backend/Dockerfile.prod backend`, `-f frontend/Dockerfile.prod frontend`; revocar el PAT de GitHub.
