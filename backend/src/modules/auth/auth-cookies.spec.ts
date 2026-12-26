import { describe, expect, it } from 'vitest';

import {
  REFRESH_COOKIE,
  REFRESH_COOKIE_PATH,
  refreshCookieOptions,
} from './auth-cookies.js';

describe('refreshCookieOptions', () => {
  const maxAge = 7 * 24 * 60 * 60 * 1000;

  it('expone nombre y path estables de la cookie de refresh', () => {
    expect(REFRESH_COOKIE).toBe('refresh_token');
    expect(REFRESH_COOKIE_PATH).toBe('/api/auth');
  });

  it('en producción usa sameSite none y secure para cross-site (Railway)', () => {
    const options = refreshCookieOptions(maxAge, true);

    expect(options.sameSite).toBe('none');
    expect(options.secure).toBe(true);
    expect(options.httpOnly).toBe(true);
    expect(options.path).toBe(REFRESH_COOKIE_PATH);
    expect(options.maxAge).toBe(maxAge);
  });

  it('en desarrollo mantiene sameSite lax y sin secure (localhost)', () => {
    const options = refreshCookieOptions(maxAge, false);

    expect(options.sameSite).toBe('lax');
    expect(options.secure).toBe(false);
    expect(options.httpOnly).toBe(true);
    expect(options.path).toBe(REFRESH_COOKIE_PATH);
  });
});
