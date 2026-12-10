import { fileURLToPath } from 'node:url'
import { defineConfig, searchForWorkspaceRoot } from 'vite'
import react from '@vitejs/plugin-react'

// La vista Validación importa datos/mediciones_tinkercad_3x3.csv, que está fuera de frontend/.
const DATOS = fileURLToPath(new URL('../datos', import.meta.url))

// En desarrollo, /api/* se reenvía al backend FastAPI (uvicorn en el puerto 8000),
// así el navegador no necesita CORS. Otra URL: definir VITE_API_URL.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    fs: { allow: [searchForWorkspaceRoot(process.cwd()), DATOS] },
    proxy: {
      '/api': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
        rewrite: (ruta) => ruta.replace(/^\/api/, ''),
      },
    },
  },
})
