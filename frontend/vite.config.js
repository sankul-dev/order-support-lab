import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// In development, calls to /api are forwarded to the Java backend on port 8080
export default defineConfig({
  plugins: [react()],
  server: {
    port: 3000,
    proxy: { '/api': 'http://localhost:8080' },
  },
})
