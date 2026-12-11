import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// The FastAPI backend serves both REST (/api) and the WebSocket gateway (/ws).
const BACKEND_URL = 'http://localhost:8000'

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    // Fail loudly instead of silently moving to another port when 5173 is taken.
    strictPort: true,
    proxy: {
      '/api': {
        target: BACKEND_URL,
        changeOrigin: true,
      },
      // Regex (leading "^") so only the gateway path is proxied, not source files under "/ws*".
      '^/ws(\\?.*)?$': {
        target: BACKEND_URL,
        changeOrigin: true,
        ws: true,
      },
    },
  },
})
