import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";
import svgr from "vite-plugin-svgr";
// https://vite.dev/config/

export default defineConfig({
  build: { outDir: "dist" },
  plugins: [react(), svgr()],
  base: "/",
  server: {
    // The backend builds /config.json from its environment (ENTRA__*, REDIRECT_URL,
    // ENDPOINT_URL), so the dev server asks the backend instead of a static file.
    proxy: { "/config.json": "http://localhost:8000" },
  },
});
