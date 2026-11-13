import path from "node:path";
import { defineConfig, type Plugin } from "vite";
import react from "@vitejs/plugin-react";

/**
 * Two pages are built from this project:
 *   /      → index.html      public landing page (src/landing)
 *   /app/  → app/index.html  Telegram Mini App   (src/main.tsx)
 *
 * In production nginx sends every /app/* path to app/index.html (see
 * nginx.conf). This plugin gives the dev server the same SPA fallback so
 * deep links such as /app/wallet work locally too.
 */
function miniAppFallback(): Plugin {
  return {
    name: "mini-app-spa-fallback",
    configureServer(server) {
      server.middlewares.use((req, _res, next) => {
        const url = req.url ?? "";
        const isPageRequest = url.startsWith("/app") && !url.split("?")[0].includes(".");
        if (isPageRequest) req.url = "/app/index.html";
        next();
      });
    },
  };
}

// https://vite.dev/config/
export default defineConfig({
  plugins: [react(), miniAppFallback()],
  resolve: {
    alias: {
      "@": path.resolve(__dirname, "./src"),
    },
  },
  server: {
    host: "0.0.0.0",
    port: 5173,
    strictPort: true,
    proxy: {
      "/api": {
        target: process.env.VITE_API_BASE_URL ?? "http://localhost:8000",
        changeOrigin: true,
        secure: false,
      },
    },
  },
  build: {
    outDir: "dist",
    sourcemap: false,
    target: "es2022",
    chunkSizeWarningLimit: 1000,
    rollupOptions: {
      input: {
        landing: path.resolve(__dirname, "index.html"),
        app: path.resolve(__dirname, "app/index.html"),
      },
      output: {
        // Long-lived vendor chunks. Matching by path (instead of a package
        // map) keeps landing-only and app-only code from leaking into each
        // other's chunks: the landing page needs only `react`.
        manualChunks(id) {
          if (!id.includes("node_modules")) return undefined;
          if (/node_modules\/(react|react-dom|scheduler)\//.test(id)) return "react";
          if (/node_modules\/(react-router|react-router-dom)\//.test(id)) return "router";
          if (id.includes("node_modules/@twa-dev/")) return "telegram";
          if (id.includes("node_modules/@tanstack/")) return "query";
          return undefined;
        },
      },
    },
  },
});
