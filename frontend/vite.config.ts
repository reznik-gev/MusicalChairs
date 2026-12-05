import { fileURLToPath, URL } from "node:url";

import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import type { Connect, Plugin } from "vite";
import { defineConfig } from "vitest/config";

/**
 * `GET /version.json` in `pnpm dev` and `pnpm preview`, as musical-chairs-web's nginx answers it in production: the
 * release from MUSICAL_CHAIRS_VERSION, or 0.0.0-dev. Nothing compiles the version into the app, so a release
 * candidate's images can be promoted to the release unchanged (docs/0161). The demo sets it to show a release in the
 * guide's GIFs (docs/0156).
 */
function versionJson(): Plugin {
  const serve: Connect.NextHandleFunction = (req, res, next) => {
    if (req.url?.split("?")[0] !== "/version.json") return next();
    res.setHeader("Content-Type", "application/json");
    res.setHeader("Cache-Control", "no-cache");
    res.end(JSON.stringify({ version: process.env.MUSICAL_CHAIRS_VERSION || "0.0.0-dev" }));
  };
  return {
    name: "musical-chairs-version-json",
    configureServer: (server) => void server.middlewares.use(serve),
    configurePreviewServer: (server) => void server.middlewares.use(serve),
  };
}

// In development the browser talks to Vite only; /api and /auth are proxied so that
// frontend, API and Keycloak share one origin, as nginx does in production (docs/0038, 0060).
export default defineConfig(({ mode }) => ({
  plugins: [react(), tailwindcss(), versionJson()],
  define: {
    // `vite build --mode bench` includes the /bench routes (docs/0073).
    "import.meta.env.VITE_BENCH": JSON.stringify(mode === "bench" ? "1" : ""),
  },
  build: {
    ...(mode === "bench" ? { outDir: "dist-bench" } : {}),
    // The main chunk is library code (React, Radix, TanStack, i18next): ~180 kB gzipped, fine
    // for a desktop app on the company network (docs/0087). Pages load lazily on top of it;
    // raise this only with a reason.
    chunkSizeWarningLimit: 700,
  },
  resolve: {
    alias: { "@": fileURLToPath(new URL("./src", import.meta.url)) },
  },
  server: {
    port: 5173,
    proxy: {
      "/api": "http://localhost:8000",
      "/auth": "http://localhost:8080",
      "/healthz": "http://localhost:8000", // dev-only smoke check on the home page
    },
  },
  test: {
    // The editor core is headless (docs/0052), so its tests run without a DOM. Screen tests
    // (*.test.tsx) opt into jsdom with a `// @vitest-environment jsdom` comment.
    environment: "node",
    include: ["src/**/*.test.ts", "src/**/*.test.tsx"],
    setupFiles: ["src/test/setup.ts"],
    // `// @vitest-environment slow-teardown`: jsdom that outlives its window (src/test/).
    alias: {
      "vitest-environment-slow-teardown": fileURLToPath(
        new URL("./src/test/slowTeardownEnvironment.ts", import.meta.url),
      ),
    },
    // Screen tests render the whole app; with every file running in parallel a slow machine
    // can need more than the default 5 s for one test.
    testTimeout: 15_000,
    // `pnpm test:coverage` measures the app's own code. CI runs it every time and keeps the report
    // from each push to main. It's a report, not a gate, so there are no thresholds (docs/0114).
    coverage: {
      provider: "v8",
      include: ["src/**/*.{ts,tsx}"],
      exclude: ["src/**/*.test.{ts,tsx}", "src/test/**", "src/bench/**", "src/api/schema.d.ts"],
      reporter: ["text-summary", "html", "lcov", "json-summary"],
      reportsDirectory: "coverage",
    },
  },
}));
