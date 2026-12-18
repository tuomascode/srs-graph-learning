import { join } from "node:path";
import react from "@vitejs/plugin-react";
import { resolve } from "path";
import { defineConfig, loadEnv } from "vite";
import { fsApiPlugin } from "./plugin/fs-api.mjs";

const REPO_ROOT = resolve(__dirname, "../..");

export default defineConfig(({ mode }) => {
  // Load .env from the repo root (not the flash-card-app dir).
  // Inject into process.env so the Vite plugin (Node.js) can read it.
  const env = loadEnv(mode, REPO_ROOT, "");
  for (const [k, v] of Object.entries(env)) {
    if (!(k in process.env)) process.env[k] = v;
  }
  // Vitest only: fall back to the bundled test-graph. A dev server with no map
  // dir configured fails fast in fsApiPlugin with a "run ./setup" hint.
  if (mode === "test" && !process.env.FLASHCARD_MAP_DIR) {
    process.env.FLASHCARD_MAP_DIR = join(REPO_ROOT, "graphs", "test-graph");
  }

  return {
    plugins: [react(), fsApiPlugin()],
    test: {
      environment: "node",
      include: ["tests/**/*.test.{js,jsx}"],
      coverage: {
        provider: "v8",
        include: ["src/**/*.{js,jsx}"],
        reporter: ["text", "lcov"],
      },
    },
  };
});
