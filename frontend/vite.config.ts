import { defineConfig } from "vite";

export default defineConfig({
  build: {
    outDir: "../custom_components/entity_audit_log/frontend",
    emptyOutDir: true,
    target: "es2022",
    lib: {
      entry: "src/index.ts",
      formats: ["es"],
      fileName: () => "entity-audit-log.js",
    },
  },
  define: { "process.env.NODE_ENV": '"production"' },
  test: { environment: "happy-dom", include: ["tests/**/*.test.ts"] },
} as never);
