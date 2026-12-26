import type { CookieOptions } from 'express';

export const REFRESH_COOKIE = 'refresh_token';
export const REFRESH_COOKIE_PATH = '/api/auth';

/**
 * Opciones de la cookie httpOnly de refresh.
 *
 * En producción (Railway) el frontend y la API viven en dominios distintos,
 * así que la cookie debe viajar en peticiones cross-site: `SameSite=None`
 * exige además `Secure` (Railway sirve HTTPS). En desarrollo local se mantiene
 * `lax`, que es más estricto y alcanza por ser mismo host.
 */
export function refreshCookieOptions(
  maxAge: number,
  isProduction: boolean,
): CookieOptions {
  return {
    httpOnly: true,
    sameSite: isProduction ? 'none' : 'lax',
    secure: isProduction,
    path: REFRESH_COOKIE_PATH,
    maxAge,
  };
}
