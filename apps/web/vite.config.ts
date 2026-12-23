import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

export default defineConfig({
  plugins: [react()],
  build: { target: "es2023", chunkSizeWarningLimit: 1500, assetsInlineLimit: 0 },
  server: { port: 5173, proxy: { "/api": { target: "http://localhost:8777", headers: { cookie: process.env.CORTEXA_COOKIE ?? "" }, changeOrigin: true, configure: (p) => p.on("proxyReq", (r) => r.removeHeader("origin")) } } },
});
