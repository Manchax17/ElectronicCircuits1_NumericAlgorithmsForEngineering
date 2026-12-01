import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// En desarrollo, /api/* se reenvía al backend FastAPI (uvicorn en el puerto 8000),
// así el navegador no necesita CORS. Otra URL: definir VITE_API_URL.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
        rewrite: (ruta) => ruta.replace(/^\/api/, ''),
      },
    },
  },
})
