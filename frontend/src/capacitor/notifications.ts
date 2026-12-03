import { Capacitor } from '@capacitor/core';
import { LocalNotifications } from '@capacitor/local-notifications';

export interface RainTomorrow {
  date: string;
  precipitation_mm: number;
  probability: number | null;
  message: string;
}

/** Stable id per forecast date, so re-opening the weather screen never schedules duplicates. */
const idFor = (date: string) => Number(date.replace(/-/g, '')) % 2_000_000_000;

/**
 * Schedules the day-before rain notification on the phone (native app only).
 * Fires at 18:00 today, or in one minute if that time has already passed.
 * Limitation: it is scheduled when the app fetches the forecast; there is no background fetch.
 */
export async function scheduleRainAlert(alert: RainTomorrow, title: string): Promise<boolean> {
  if (!Capacitor.isNativePlatform()) return false;
  try {
    const perm = await LocalNotifications.requestPermissions();
    if (perm.display !== 'granted') return false;
    const at = new Date();
    at.setHours(18, 0, 0, 0);
    if (at.getTime() <= Date.now()) at.setTime(Date.now() + 60_000);
    const id = idFor(alert.date);
    await LocalNotifications.cancel({ notifications: [{ id }] });
    await LocalNotifications.schedule({
      notifications: [{ id, title, body: alert.message, schedule: { at, allowWhileIdle: true } }],
    });
    return true;
  } catch (err) {
    console.warn('Rain notification not scheduled:', err);
    return false;
  }
}
