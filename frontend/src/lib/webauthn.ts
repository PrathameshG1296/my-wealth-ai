import { apiRequest } from "./api";

function b64urlToUint8Array(b64url: string): Uint8Array {
  const pad = "=".repeat((4 - (b64url.length % 4)) % 4);
  const b64 = (b64url + pad).replace(/-/g, "+").replace(/_/g, "/");
  const raw = atob(b64);
  const arr = new Uint8Array(raw.length);
  for (let i = 0; i < raw.length; i++) arr[i] = raw.charCodeAt(i);
  return arr;
}

function bufferToB64url(buf: ArrayBuffer): string {
  const bytes = new Uint8Array(buf);
  let binary = "";
  for (let i = 0; i < bytes.byteLength; i++) binary += String.fromCharCode(bytes[i]);
  return btoa(binary).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

export function isWebAuthnSupported(): boolean {
  return typeof window !== "undefined" && Boolean(window.PublicKeyCredential && navigator.credentials);
}

export async function registerBiometricPasskey(label = "Fingerprint / Face ID"): Promise<boolean> {
  if (!isWebAuthnSupported()) {
    throw new Error("Biometric WebAuthn is not supported in this browser/context.");
  }
  const opts = await apiRequest<any>("/api/auth/webauthn/register-options", { method: "POST" });
  const cred = (await navigator.credentials.create({
    publicKey: {
      challenge: b64urlToUint8Array(opts.challenge) as BufferSource,
      rp: opts.rp,
      user: {
        id: new TextEncoder().encode(opts.user.id),
        name: opts.user.name,
        displayName: opts.user.displayName,
      },
      pubKeyCredParams: opts.pubKeyCredParams,
      authenticatorSelection: opts.authenticatorSelection,
      timeout: opts.timeout,
    },
  })) as PublicKeyCredential | null;

  if (!cred) throw new Error("Biometric registration was cancelled.");
  const resp = cred.response as AuthenticatorAttestationResponse;

  await apiRequest("/api/auth/webauthn/register-verify", {
    method: "POST",
    body: JSON.stringify({
      challenge_id: opts.challenge_id,
      credential_id: bufferToB64url(cred.rawId),
      public_key_b64: bufferToB64url(resp.attestationObject),
      device_label: label,
    }),
  });
  return true;
}

export async function unlockWithBiometrics(): Promise<boolean> {
  if (!isWebAuthnSupported()) {
    throw new Error("Biometric WebAuthn is not supported on this device.");
  }
  const opts = await apiRequest<any>("/api/auth/webauthn/auth-options", { method: "POST" });
  const assertion = (await navigator.credentials.get({
    publicKey: {
      challenge: b64urlToUint8Array(opts.challenge) as BufferSource,
      rpId: opts.rpId,
      allowCredentials: (opts.allowCredentials || []).map((c: any) => ({
        type: "public-key",
        id: b64urlToUint8Array(c.id) as BufferSource,
      })),
      userVerification: "required",
      timeout: opts.timeout,
    },
  })) as PublicKeyCredential | null;

  if (!assertion) throw new Error("Biometric unlock cancelled.");
  const resp = assertion.response as AuthenticatorAssertionResponse;

  await apiRequest("/api/auth/webauthn/auth-verify", {
    method: "POST",
    body: JSON.stringify({
      challenge_id: opts.challenge_id,
      credential_id: bufferToB64url(assertion.rawId),
      client_data_json: bufferToB64url(resp.clientDataJSON),
      authenticator_data: bufferToB64url(resp.authenticatorData),
      signature: bufferToB64url(resp.signature),
    }),
  });
  return true;
}
