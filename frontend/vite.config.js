import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// npm run dev   -> http://localhost:5173 (запросы /api проксируются на Spring Boot :8080)
// npm run build -> собирает сайт в ../src/main/resources/static, его отдаёт Spring Boot
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: { '/api': 'http://localhost:8080' },
  },
  build: {
    outDir: '../src/main/resources/static',
    emptyOutDir: true,
    chunkSizeWarningLimit: 1200,
  },
})
