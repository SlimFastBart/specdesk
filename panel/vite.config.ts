import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

// In development the panel talks to the specdesk server on port 8000.
export default defineConfig({
  plugins: [react()],
  base: "./",
  server: { proxy: { "/api": "http://127.0.0.1:8000" } },
  test: { environment: "jsdom", globals: true },
});
