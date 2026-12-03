/**
 * Geolocation wrapper: uses Capacitor Geolocation if available in native runtime,
 * falling back gracefully to HTML5 navigator.geolocation in standard browsers.
 */

export interface GeoCoordinates {
  latitude: number;
  longitude: number;
}

export async function getCurrentCoordinates(): Promise<GeoCoordinates> {
  // Check if Capacitor native Geolocation plugin is available on window object
  const win = window as any;
  if (win?.Capacitor?.isPluginAvailable?.('Geolocation')) {
    try {
      const { Geolocation } = await import('@capacitor/geolocation');
      const position = await Geolocation.getCurrentPosition({
        enableHighAccuracy: true,
        timeout: 10000,
      });
      return {
        latitude: position.coords.latitude,
        longitude: position.coords.longitude,
      };
    } catch (err) {
      console.warn('Capacitor Geolocation error, falling back to browser API:', err);
    }
  }

  // Graceful Web Browser fallback
  return new Promise((resolve, reject) => {
    if (!navigator.geolocation) {
      reject(new Error('Geolocation is not supported by your browser.'));
      return;
    }

    navigator.geolocation.getCurrentPosition(
      (pos) => {
        resolve({
          latitude: Number(pos.coords.latitude.toFixed(6)),
          longitude: Number(pos.coords.longitude.toFixed(6)),
        });
      },
      (err) => {
        reject(new Error(err.message || 'Failed to obtain current GPS location.'));
      },
      {
        enableHighAccuracy: true,
        timeout: 10000,
      },
    );
  });
}
