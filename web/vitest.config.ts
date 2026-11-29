import { defineConfig } from "vitest/config";
export default defineConfig({ test: { environment: "jsdom", include: ["tests/**/*.test.tsx"], minWorkers: 1, maxWorkers: 1 } });
