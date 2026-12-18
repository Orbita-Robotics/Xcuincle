import basicSsl from "@vitejs/plugin-basic-ssl";
import { defineConfig } from "vite";

// The browser talks to ONE origin; Vite forwards API calls and the WebSocket to the backend.
// That keeps HTTPS working (needed for speech recognition on the phone) without mixed content.
const target = process.env.BACKEND_URL ?? "http://localhost:8000";
const api = ["/programs", "/queue", "/estop", "/voice", "/state"];

export default defineConfig({
  plugins: process.env.HTTPS === "1" ? [basicSsl()] : [],
  server: {
    host: true,
    proxy: {
      ...Object.fromEntries(api.map((p) => [p, target])),
      "/ws": { target, ws: true },
    },
  },
});
