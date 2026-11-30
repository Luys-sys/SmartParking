import { clearSession, getAccessToken } from "./session";

const baseUrl = (import.meta.env.VITE_API_BASE_URL || "https://localhost:7205/api").replace(/\/$/, "");

async function request(method, path, body, { signal, timeout, authenticated = true } = {}) {
  if (timeout) {
    const deadline = AbortSignal.timeout(timeout);
    signal = signal ? AbortSignal.any([signal, deadline]) : deadline;
  }

  const accessToken = authenticated ? getAccessToken() : undefined;
  const headers = new Headers();
  if (body !== undefined) headers.set("Content-Type", "application/json");
  if (accessToken) headers.set("Authorization", `Bearer ${accessToken}`);

  const response = await fetch(baseUrl + path, {
    method,
    signal,
    headers,
    body: body === undefined ? undefined : JSON.stringify(body),
    credentials: "omit",
    redirect: "error",
    cache: "no-store",
  });
  if (response.status === 401 && accessToken) clearSession(accessToken);

  const content = await response.text();
  const data = content && response.headers.get("content-type")?.includes("json")
    ? JSON.parse(content)
    : content;
  if (!response.ok) {
    const error = new Error(`Request failed with status ${response.status}`);
    error.response = { data, status: response.status };
    throw error;
  }
  return { data, status: response.status };
}

const api = {
  get: (path, options) => request("GET", path, undefined, options),
  post: (path, body, options) => request("POST", path, body, options),
  put: (path, body) => request("PUT", path, body),
  delete: (path) => request("DELETE", path),
};

export default api;
