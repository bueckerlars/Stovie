/** `navigator.credentials` with the JSON forms the backend speaks. */

export const passkeysSupported = () =>
  typeof PublicKeyCredential !== 'undefined' &&
  typeof PublicKeyCredential.parseRequestOptionsFromJSON === 'function' &&
  typeof PublicKeyCredential.parseCreationOptionsFromJSON === 'function';

export const passkeyAutofillSupported = async () =>
  (await PublicKeyCredential.isConditionalMediationAvailable?.()) ?? false;

/** Null when the user cancels: the browser reports that, a timeout and "no passkey" alike. */
async function unlessCancelled(request: Promise<Credential | null>): Promise<unknown> {
  try {
    return ((await request) as PublicKeyCredential | null)?.toJSON() ?? null;
  } catch (e) {
    if (e instanceof DOMException && e.name === 'NotAllowedError') return null;
    throw e;
  }
}

export const createPasskey = (options: PublicKeyCredentialCreationOptionsJSON) =>
  unlessCancelled(
    navigator.credentials.create({
      publicKey: PublicKeyCredential.parseCreationOptionsFromJSON(options)
    })
  );

/** With `autofill`, waits for a choice in an `autocomplete="… webauthn"` field instead of asking now. */
export const getPasskey = (
  options: PublicKeyCredentialRequestOptionsJSON,
  signal: AbortSignal,
  autofill = false
) =>
  unlessCancelled(
    navigator.credentials.get({
      publicKey: PublicKeyCredential.parseRequestOptionsFromJSON(options),
      signal,
      ...(autofill && { mediation: 'conditional' as const })
    })
  );
