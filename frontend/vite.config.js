import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  server: { fs: { allow: ['.', '../evaluation/step17_examples'] } },
  plugins: [react(), tailwindcss()],
})
