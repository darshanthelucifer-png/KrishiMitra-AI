import type { CapacitorConfig } from '@capacitor/cli';

const config: CapacitorConfig = {
  appId: 'com.krishimitra.ai',
  appName: 'KrishiMitra AI',
  webDir: 'dist',
  server: {
    androidScheme: 'https',
    // HTTPS only: the APK can never talk to the backend over plain HTTP.
    cleartext: false,
  },
};

export default config;
