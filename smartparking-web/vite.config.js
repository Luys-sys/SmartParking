import process from "node:process";
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig(() => {
  const apiTarget = process.env.S5_API_PROXY_TARGET;
  const proxy = apiTarget ? { "/api": { target: apiTarget } } : undefined;
  const revision = process.env.VITE_BUILD_REVISION;

  return {
    plugins: [
      react(),
      {
        name: "smartparking-build-revision",
        transformIndexHtml() {
          return revision
            ? [{ tag: "meta", attrs: { name: "smartparking-revision", content: revision }, injectTo: "head" }]
            : [];
        },
      },
    ],
    server: { port: 5173, strictPort: true, proxy },
    preview: { port: 5173, strictPort: true, proxy },
  };
});
