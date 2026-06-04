import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: {
      '@': '/src',
    },
  },
  server: {
    port: 5001,
    proxy: {
      '/api': {
        target: 'http://localhost:8002',
        changeOrigin: true,
      },
    },
  },
  preview: {
    port: 5001,
    host: '0.0.0.0',
    allowedHosts: ['crm.csense.airivu.in', 'localhost'],
  },
  build: {
    outDir: 'dist',
  },
  define: {
    'import.meta.env': 'import.meta.env',
  },
})
