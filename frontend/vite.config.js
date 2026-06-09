import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig({
  plugins: [react()],
  clearScreen: false,
  server: {
    port: 5173,
    strictPort: true,
    // Avoid opening a browser tab when Tauri runs `beforeDevCommand`
    open: !process.env.TAURI_CLI_VER,
  },
  envDir: '.',
});
