import { describe, expect, it } from 'vitest';
import { ApiError, errorMessage } from './errors';

const problem = (code: string, status = 422) => new ApiError(status, { code, status });

describe('errorMessage', () => {
  it.each([
    ['invalid_credentials', 'E-Mail oder Passwort falsch'],
    ['rate_limited', 'Zu viele Versuche. Warte einen Moment und versuch es dann noch einmal.'],
    ['password_too_short', 'Das Passwort braucht mindestens 12 Zeichen.'],
    ['password_too_long', 'Das Passwort ist zu lang (höchstens 72 Byte).'],
    ['password_common', 'Dieses Passwort ist zu verbreitet. Wähle ein anderes.'],
    ['invite_required', 'Zum Registrieren brauchst du einen Einladungslink.'],
    ['invalid_invite', 'Dieser Einladungslink ist ungültig oder abgelaufen.'],
    ['registration_closed', 'Neue Registrierungen sind gerade geschlossen.'],
    ['setup_required', 'Die Einrichtung ist noch nicht abgeschlossen.'],
    ['invalid_link', 'Dieser Link ist ungültig oder abgelaufen.'],
    ['wrong_password', 'Das aktuelle Passwort stimmt nicht.'],
    ['last_admin', 'Es muss mindestens einen aktiven Admin geben.'],
    ['forbidden', 'Dafür fehlt dir die Berechtigung.']
  ])('maps %s', (code, message) => {
    expect(errorMessage(problem(code))).toBe(message);
  });

  it('falls back for unknown codes and network errors', () => {
    expect(errorMessage(problem('boom', 500))).toContain('Das hat nicht geklappt');
    expect(errorMessage(new TypeError('Failed to fetch'))).toContain('Keine Verbindung');
  });
});
