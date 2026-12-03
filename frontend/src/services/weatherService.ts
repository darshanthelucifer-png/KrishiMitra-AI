import { api } from './api';

export interface WeatherCurrent {
  temperature: number;
  apparent_temperature: number;
  humidity: number;
  precipitation: number;
  weather_code: number;
  weather_description: string;
  wind_speed: number;
}

export interface WeatherDaily {
  time: string[];
  temperature_2m_max: number[];
  temperature_2m_min: number[];
  precipitation_sum: number[];
  precipitation_probability_max: (number | null)[];
  weather_code: number[];
}

export interface AdverseWarning {
  has_warning: boolean;
  severity: string;
  warning_type?: string;
  title: string;
  description: string;
  recommendations: string[];
  spoken_advisory?: string;
  language?: string;
}

import type { RainTomorrow } from '../capacitor/notifications';

export interface WeatherResponse {
  latitude: number;
  longitude: number;
  location_name: string;
  current: WeatherCurrent;
  daily: WeatherDaily;
  adverse_warning: AdverseWarning;
  /** Set when tomorrow's forecast rain crosses the alert threshold. */
  rain_tomorrow?: RainTomorrow | null;
  language?: string;
  crop_name?: string;
}

export interface GeocodeResult {
  name: string;
  state?: string;
  country?: string;
  latitude: number;
  longitude: number;
}

export const weatherService = {
  async getWeather(lat: number, lon: number, lang: string = 'en', crop?: string): Promise<WeatherResponse> {
    const cropParam = crop ? `&crop=${encodeURIComponent(crop)}` : '';
    return api.get<WeatherResponse>(`/weather?lat=${lat}&lon=${lon}&lang=${lang}${cropParam}`);
  },

  async searchLocation(query: string): Promise<GeocodeResult[]> {
    return api.get<GeocodeResult[]>(`/weather/search?query=${encodeURIComponent(query)}`);
  },
};
