const baseUrl = (import.meta.env.VITE_API_BASE_URL || "https://localhost:7205/api").replace(/\/$/, "");

async function request(method, path, body, { signal, timeout } = {}) {
  if (timeout) {
    const deadline = AbortSignal.timeout(timeout);
    signal = signal ? AbortSignal.any([signal, deadline]) : deadline;
  }

  const response = await fetch(baseUrl + path, {
    method,
    signal,
    headers: body === undefined ? undefined : { "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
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
  post: (path, body) => request("POST", path, body),
  put: (path, body) => request("PUT", path, body),
  delete: (path) => request("DELETE", path),
};

export default api;
