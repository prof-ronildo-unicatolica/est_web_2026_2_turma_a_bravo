import { defineConfig } from 'vitest/config'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    host: true
  },
  // Testes de componentes (React Testing Library + jsdom): npm run test:componentes
  test: {
    environment: 'jsdom',
    setupFiles: ['./tests/componentes/setup.js'],
    include: ['tests/componentes/**/*.test.{js,jsx}'],
    css: false,
    restoreMocks: true,
  }
})
