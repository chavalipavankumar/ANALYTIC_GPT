import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,          // Lock frontend to port 5173
    strictPort: false,   // Allow fallback if 5173 is already in use
    open: true,          // Auto-open browser on start
    proxy: {
      // Forward all /api/* requests to FastAPI backend
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
    },
  },
})
