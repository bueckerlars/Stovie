/** RFC 9457 Problem Details as sent by the backend (`application/problem+json`). */
export type ProblemDetails = {
  type?: string;
  title?: string;
  status?: number;
  detail?: string;
  instance?: string;
  [extension: string]: unknown;
};

export class ApiError extends Error {
  readonly status: number;
  readonly problem: ProblemDetails;

  constructor(status: number, problem: ProblemDetails) {
    super(problem.detail ?? problem.title ?? `HTTP ${status}`);
    this.name = 'ApiError';
    this.status = status;
    this.problem = problem;
  }
}

export async function toApiError(response: Response): Promise<ApiError> {
  let problem: ProblemDetails = { status: response.status, title: response.statusText };
  try {
    const type = response.headers.get('content-type') ?? '';
    if (type.includes('json')) problem = { ...problem, ...(await response.json()) };
  } catch {
    // Body is not valid JSON, keep the status based problem.
  }
  return new ApiError(response.status, problem);
}

const MESSAGES: Record<string, string> = {
  invalid_credentials: 'E-Mail oder Passwort falsch',
  rate_limited: 'Zu viele Versuche. Warte einen Moment und versuch es dann noch einmal.',
  password_too_short: 'Das Passwort braucht mindestens 12 Zeichen.',
  password_too_long: 'Das Passwort ist zu lang (höchstens 72 Byte).',
  password_common: 'Dieses Passwort ist zu verbreitet. Wähle ein anderes.',
  invite_required: 'Zum Registrieren brauchst du einen Einladungslink.',
  invalid_invite: 'Dieser Einladungslink ist ungültig oder abgelaufen.',
  registration_closed: 'Neue Registrierungen sind gerade geschlossen.',
  setup_required: 'Die Einrichtung ist noch nicht abgeschlossen.',
  invalid_link: 'Dieser Link ist ungültig oder abgelaufen.',
  wrong_password: 'Das aktuelle Passwort stimmt nicht.',
  passkey_rejected: 'Der Passkey wurde nicht akzeptiert.',
  passkey_expired: 'Das hat zu lange gedauert. Versuch es noch einmal.',
  too_many_passkeys: 'Mehr als 20 Passkeys gehen nicht. Entferne zuerst einen.',
  last_admin: 'Es muss mindestens einen aktiven Admin geben.',
  too_many_images: 'Mehr Bilder gehen nicht. Entferne zuerst eins.',
  image_too_large: 'Das Bild ist zu groß.',
  image_type_unsupported: 'Dieses Bildformat wird nicht unterstützt. Nimm JPEG, PNG oder WebP.',
  image_heic_unsupported: 'HEIC-Bilder werden nicht unterstützt. Exportiere das Bild als JPEG.',
  image_invalid: 'Mit diesem Bild stimmt etwas nicht.',
  file_too_large: 'Die Datei ist größer als 15 MB.',
  servings_unknown: 'Für dieses Rezept sind keine Portionen angegeben.',
  no_recipe_found: 'Auf dieser Seite wurde kein Rezept erkannt. Du kannst es manuell anlegen.',
  fetch_failed: 'Die Seite konnte nicht abgerufen werden.',
  fetch_timeout: 'Die Seite hat zu lange gebraucht. Versuch es später noch einmal.',
  url_not_allowed: 'Diese Adresse darf nicht abgerufen werden.',
  validation_error: 'Einige Angaben stimmen nicht. Prüfe die markierten Felder.',
  title_required: 'Gib dem Rezept einen Titel.',
  ingredient_empty: 'Eine Zutat braucht einen Namen.',
  invalid_source_url: 'Die Quelle muss ein Link mit http:// oder https:// sein.',
  slug_taken: 'Diesen Link-Namen gibt es schon. Nimm einen anderen.',
  slug_invalid: 'Erlaubt sind Kleinbuchstaben, Ziffern und Bindestriche, 3 bis 64 Zeichen.',
  slug_reserved: 'Dieser Link-Name ist reserviert. Nimm einen anderen.',
  expires_in_past: 'Das Ablaufdatum liegt in der Vergangenheit.',
  login_required: 'Dafür musst du dich anmelden.',
  not_found: 'Das gibt es nicht (mehr).',
  not_owner: 'Nur der Ersteller kann dieses Rezept bearbeiten.',
  bring_login_failed:
    'Bring! hat die Anmeldung abgelehnt. Prüfe E-Mail und Passwort. Wenn du dich bei Bring! mit Google oder Apple anmeldest, lege dort zuerst ein Passwort an.',
  bring_unavailable: 'Bring! antwortet gerade nicht. Versuch es später noch einmal.',
  bring_send_unconfirmed:
    'Bring! hat das Senden nicht bestätigt. Schau in Bring! nach, ob etwas angekommen ist, bevor du es noch einmal versuchst.',
  bring_list_missing: 'Diese Liste gibt es in Bring! nicht mehr. Wähle eine andere.',
  bring_not_connected: 'Bring! ist noch nicht verbunden.',
  forbidden: 'Dafür fehlt dir die Berechtigung.'
};

/** `DOMException`s of `navigator.credentials`, by name. */
const BROWSER_MESSAGES: Record<string, string> = {
  InvalidStateError: 'Hier gibt es schon einen Passkey für dein Konto.',
  SecurityError: 'Passkeys funktionieren unter dieser Adresse nicht.'
};

/** German UI message for any thrown value, keyed by the problem+json `code`. */
export function errorMessage(error: unknown): string {
  if (error instanceof ApiError) {
    const code = error.problem.code;
    // These name the date the limit resets, which only the server knows.
    if ((code === 'ai_limit_reached' || code === 'ai_disabled') && error.problem.detail)
      return error.problem.detail;
    if (typeof code === 'string' && MESSAGES[code]) return MESSAGES[code];
    return 'Das hat nicht geklappt. Versuch es gleich noch einmal.';
  }
  if (error instanceof DOMException && BROWSER_MESSAGES[error.name])
    return BROWSER_MESSAGES[error.name];
  return 'Keine Verbindung zum Server. Prüfe deine Verbindung und versuch es noch einmal.';
}
