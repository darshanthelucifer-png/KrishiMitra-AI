/// <reference types="vitest" />
import { defineConfig, loadEnv } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig(({ mode }) => {
  // `npm run build:android` uses mode "android": refuse to build an APK that talks to HTTP or localhost.
  if (mode === 'android') {
    const apiUrl = loadEnv(mode, process.cwd(), 'VITE_').VITE_API_URL || '';
    if (!apiUrl.startsWith('https://') || apiUrl.includes('localhost')) {
      throw new Error('Android build needs VITE_API_URL=https://<your-backend>/api/v1 in .env.android');
    }
  }
  return {
    plugins: [react()],
    esbuild: {
      drop: ['console', 'debugger'],
    },
    build: {
      sourcemap: false,
      chunkSizeWarningLimit: 1000,
    },
    test: {
      globals: true,
      environment: 'node',
    },
    css: {
      postcss: {},
    },
    server: {
      port: 5173,
      host: true,
    },
  };
});
