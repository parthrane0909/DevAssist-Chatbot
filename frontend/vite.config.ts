
/// <reference types="vitest/config" />
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig({
  plugins: [vue(), tailwindcss()],

  server: {
    port: 5173,
    host: '0.0.0.0',

    allowedHosts: [
      '.trycloudflare.com',
    ],

    proxy: {
      '/sessions': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
      },

      '/status': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
      },

      '/upload': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
      },

      '/documents': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
      },

      '/health': {
        target: 'http://127.0.0.1:8000',
        changeOrigin: true,
      },

      '/ws': {
        target: 'ws://127.0.0.1:8000',
        changeOrigin: true,
        ws: true,
      },
    },
  },

  test: {
    environment: 'jsdom',
    globals: true,
    include: ['tests/**/*.spec.ts', 'src/**/*.spec.ts'],
  },
})

