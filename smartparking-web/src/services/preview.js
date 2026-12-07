import { clearSession, getAccessToken } from "./session";

const configuredOrigin = import.meta.env.VITE_S5_PREVIEW_ORIGIN ?? "";
export const previewOrigin = window.location.origin === "http://localhost:5173" &&
  /^http:\/\/localhost:\d{4,5}$/.test(configuredOrigin) ? configuredOrigin : null;

export function spaceSignature(spaces) {
  return spaces.map(({ slotId, occupancy }) => `${slotId}:${occupancy}`).sort().join(",");
}

export async function readPreview({ lotId, frameId, observedAt, publishedAt, signature }, signal) {
  const token = getAccessToken();
  if (!previewOrigin || !token) return null;
  const response = await fetch(`${previewOrigin}/api/local-preview/${lotId}/${frameId}`, {
    signal: AbortSignal.any([signal, AbortSignal.timeout(2500)]),
    headers: { Authorization: `Bearer ${token}`, "X-Parking-Preview": "1" },
    cache: "no-store",
    credentials: "omit",
    redirect: "error",
  });
  if (response.status === 401) clearSession(token);
  if (!response.ok) return null;
  const packet = await response.json();
  if (packet.frameId !== frameId || Date.parse(packet.capturedAt) !== Date.parse(observedAt) ||
      Date.parse(packet.publishedAt) !== Date.parse(publishedAt) || !(Date.parse(packet.expiresAt) > Date.now()) ||
      spaceSignature(packet.spaces) !== signature) return null;
  return packet;
}
