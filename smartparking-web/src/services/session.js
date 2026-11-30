import { useSyncExternalStore } from "react";

const storageKey = "smartparking.session.v1";
const homeByRole = Object.freeze({ driver: "/driver", provider: "/provider", admin: "/admin" });
const listeners = new Set();
let expiryTimer;
let currentSession = restoreSession();

function parseSession(value) {
  const user = value?.user;
  const accessToken = value?.accessToken;
  const expiresAt = value?.expiresAt;
  const expiryTime = typeof expiresAt === "string" ? Date.parse(expiresAt) : NaN;

  if (
    typeof accessToken !== "string" ||
    !/^[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+$/.test(accessToken) ||
    !Number.isFinite(expiryTime) ||
    expiryTime <= Date.now() ||
    !Number.isSafeInteger(user?.userId) ||
    user.userId <= 0 ||
    typeof user.fullName !== "string" ||
    !Object.hasOwn(homeByRole, user.role)
  ) {
    return null;
  }

  return {
    accessToken,
    expiresAt,
    expiryTime,
    user: { userId: user.userId, fullName: user.fullName, role: user.role },
  };
}

function restoreSession() {
  // The old display profile was persisted independently of authentication.
  try {
    window.localStorage.removeItem("user");
  } catch {
    // Authentication remains available when storage is disabled.
  }

  try {
    const restored = parseSession(JSON.parse(window.sessionStorage.getItem(storageKey)));
    if (restored) return restored;
  } catch {
    // Treat corrupted or unavailable storage as a signed-out session.
  }

  persistSession(null);
  return null;
}

function persistSession(value) {
  try {
    if (value) window.sessionStorage.setItem(storageKey, JSON.stringify(value));
    else window.sessionStorage.removeItem(storageKey);
  } catch {
    // The in-memory session is sufficient until the page is reloaded.
  }
}

function scheduleExpiry() {
  clearTimeout(expiryTimer);
  if (!currentSession) return;

  const { accessToken, expiryTime } = currentSession;
  const delay = Math.max(0, expiryTime - Date.now());
  expiryTimer = setTimeout(() => {
    if (currentSession?.accessToken !== accessToken) return;
    if (expiryTime <= Date.now()) clearSession(accessToken);
    else scheduleExpiry();
  }, Math.min(delay, 2_147_483_647));
}

function updateSession(value) {
  currentSession = value;
  persistSession(value);
  scheduleExpiry();
  for (const listener of listeners) listener();
}

function getSnapshot() {
  return currentSession;
}

function subscribe(listener) {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

export function startSession(value) {
  const session = parseSession(value);
  if (!session) throw new Error("The server returned an invalid session.");
  updateSession(session);
  return session.user;
}

export function clearSession(expectedToken) {
  if (currentSession && (expectedToken === undefined || currentSession.accessToken === expectedToken)) {
    updateSession(null);
  }
}

export function getAccessToken() {
  if (currentSession?.expiryTime <= Date.now()) clearSession(currentSession.accessToken);
  return currentSession?.accessToken;
}

export function useSession() {
  return useSyncExternalStore(subscribe, getSnapshot);
}

export function sessionHome(role) {
  return Object.hasOwn(homeByRole, role) ? homeByRole[role] : "/login";
}

scheduleExpiry();
