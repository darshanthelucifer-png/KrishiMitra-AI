/**
 * Camera wrapper: uses Capacitor Camera if available in native runtime,
 * falling back gracefully to HTML file input in standard browsers.
 */

export interface CapturedImage {
  dataUrl: string;
  blob?: Blob;
  format?: string;
  fileName?: string;
}

export async function capturePhoto(): Promise<CapturedImage> {
  const win = window as any;
  if (win?.Capacitor?.isPluginAvailable?.('Camera')) {
    try {
      const { Camera, CameraResultType, CameraSource } = await import('@capacitor/camera');
      const photo = await Camera.getPhoto({
        quality: 90,
        allowEditing: false,
        resultType: CameraResultType.DataUrl,
        source: CameraSource.Prompt,
      });

      if (photo.dataUrl) {
        return { dataUrl: photo.dataUrl, format: photo.format, fileName: 'camera_capture.jpg' };
      }
    } catch (err) {
      console.warn('Capacitor Camera error, falling back to file input:', err);
    }
  }

  // Graceful Web Browser fallback using hidden file input
  return new Promise((resolve, reject) => {
    const input = document.createElement('input');
    input.type = 'file';
    input.accept = 'image/*';
    input.capture = 'environment'; // hint for mobile rear camera

    input.onchange = (e: any) => {
      const file = e.target?.files?.[0];
      if (!file) {
        reject(new Error('No image was selected.'));
        return;
      }
      const reader = new FileReader();
      reader.onload = () => {
        resolve({
          dataUrl: reader.result as string,
          blob: file,
          format: file.type.split('/')[1] || 'jpeg',
          fileName: file.name,
        });
      };
      reader.onerror = (err) => reject(err);
      reader.readAsDataURL(file);
    };

    input.click();
  });
}
