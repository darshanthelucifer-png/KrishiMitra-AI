import React, { useState, useEffect } from 'react';
import {
  CloudSun,
  MapPin,
  Navigation,
  Droplets,
  Wind,
  Thermometer,
  ShieldAlert,
  CheckCircle,
  Search,
  Volume2,
  VolumeX,
  AlertTriangle,
} from 'lucide-react';
import { getCurrentCoordinates } from '../capacitor/geolocation';
import { scheduleRainAlert } from '../capacitor/notifications';

const RAIN_TITLE: Record<string, string> = {
  kn: 'ನಾಳೆ ಮಳೆ ಎಚ್ಚರಿಕೆ',
  hi: 'कल बारिश की चेतावनी',
  te: 'రేపు వర్ష హెచ్చరిక',
  en: 'Rain tomorrow',
};
const GPS_FALLBACK: Record<string, string> = {
  kn: 'GPS ಸಿಗಲಿಲ್ಲ. ಹುಬ್ಬಳ್ಳಿ-ಧಾರವಾಡದ ಹವಾಮಾನ ತೋರಿಸಲಾಗಿದೆ. ನಿಮ್ಮ ಊರನ್ನು ಹುಡುಕಿ.',
  hi: 'GPS नहीं मिला। हुब्बल्ली-धारवाड़ का मौसम दिखाया गया है। अपना शहर खोजें।',
  te: 'GPS దొరకలేదు. హుబ్బళ్లి-ధార్వాడ్ వాతావరణం చూపబడింది. మీ ఊరిని వెతకండి.',
  en: 'Could not get GPS. Showing Hubballi-Dharwad weather; search for your town.',
};
import { weatherService, type WeatherResponse, type GeocodeResult } from '../services/weatherService';
import { useAuth } from '../hooks/useAuth';
import { translations } from '../utils/translations';
import { friendlyError } from '../utils/errors';

export const WeatherView: React.FC = () => {
  const { language } = useAuth();
  const t = translations[language];

  const [weatherData, setWeatherData] = useState<WeatherResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState<GeocodeResult[]>([]);
  const [isSearching, setIsSearching] = useState(false);
  const [currentCoords, setCurrentCoords] = useState<{ lat: number; lon: number }>({
    lat: 15.3647,
    lon: 75.124,
  });
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [usingFallbackLocation, setUsingFallbackLocation] = useState(false);

  const fetchForecast = async (lat: number, lon: number, lang: string = language) => {
    setLoading(true);
    setError(null);
    setCurrentCoords({ lat, lon });
    try {
      const data = await weatherService.getWeather(lat, lon, lang);
      setWeatherData(data);
      if (data.rain_tomorrow) scheduleRainAlert(data.rain_tomorrow, RAIN_TITLE[lang] || RAIN_TITLE.en);
    } catch (err: any) {
      setError(friendlyError(err, language));
    } finally {
      setLoading(false);
    }
  };

  const handleDetectGPS = async () => {
    setLoading(true);
    setError(null);
    try {
      const pos = await getCurrentCoordinates();
      setUsingFallbackLocation(false);
      await fetchForecast(pos.latitude, pos.longitude, language);
    } catch (err: any) {
      console.warn('GPS detection failed, falling back to Karnataka Hubballi-Dharwad coords:', err);
      setUsingFallbackLocation(true);
      await fetchForecast(15.3647, 75.124, language);
    }
  };

  // Detect GPS on mount
  useEffect(() => {
    handleDetectGPS();
  }, []);

  // Re-fetch in target language when language switcher changes
  useEffect(() => {
    if (currentCoords.lat && currentCoords.lon) {
      fetchForecast(currentCoords.lat, currentCoords.lon, language);
    }
  }, [language]);

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (searchQuery.trim().length < 2) return;
    setIsSearching(true);
    try {
      const results = await weatherService.searchLocation(searchQuery);
      setSearchResults(results);
    } catch (err) {
      console.warn('Search failed:', err);
    } finally {
      setIsSearching(false);
    }
  };

  const handleSelectLocation = (loc: GeocodeResult) => {
    setSearchResults([]);
    setSearchQuery(`${loc.name}, ${loc.state || loc.country}`);
    fetchForecast(loc.latitude, loc.longitude, language);
  };

  const handleSpeakAdvisory = () => {
    if (!('speechSynthesis' in window) || !weatherData) return;

    if (isSpeaking) {
      window.speechSynthesis.cancel();
      setIsSpeaking(false);
      return;
    }

    window.speechSynthesis.cancel();
    setIsSpeaking(true);

    const spokenText = weatherData.adverse_warning.spoken_advisory || weatherData.adverse_warning.description;
    const utterance = new SpeechSynthesisUtterance(spokenText);
    const langCodes: Record<string, string> = { kn: 'kn-IN', hi: 'hi-IN', te: 'te-IN', en: 'en-IN' };
    utterance.lang = langCodes[language] || 'en-IN';
    utterance.rate = 0.92;
    utterance.pitch = 1.05;

    utterance.onend = () => setIsSpeaking(false);
    utterance.onerror = () => setIsSpeaking(false);
    window.speechSynthesis.speak(utterance);
  };

  const getWarningBadge = (type?: string) => {
    switch (type) {
      case 'rain_spray_delay':
        return {
          label: language === 'kn' ? 'ಸಿಂಪಡಣೆ ಮುಂದೂಡಿಕೆ' : 'Spray Postpone Alert',
          bg: '#dbeafe',
          color: '#1e40af',
        };
      case 'heat_irrigation':
        return {
          label: language === 'kn' ? 'ಬಿಸಿಲು & ನೀರಾವರಿ ಎಚ್ಚರಿಕೆ' : 'Heat & Irrigation Alert',
          bg: '#ffedd5',
          color: '#9a3412',
        };
      case 'wind_lodging':
        return {
          label: language === 'kn' ? 'ಬಿರುಗಾಳಿ ಎಚ್ಚರಿಕೆ' : 'High Wind Warning',
          bg: '#fef3c7',
          color: '#92400e',
        };
      case 'fungal_disease_risk':
        return {
          label: language === 'kn' ? 'ಶಿಲೀಂಧ್ರ ರೋಗದ ಅಪಾಯ' : 'Fungal Disease Alert',
          bg: '#f3e8ff',
          color: '#6b21a8',
        };
      case 'dry_spell':
        return {
          label: language === 'kn' ? 'ಒಣ ಹವೆ ಎಚ್ಚರಿಕೆ' : 'Dry Spell Warning',
          bg: '#fae8ff',
          color: '#86198f',
        };
      case 'hail_storm':
        return {
          label: language === 'kn' ? 'ಆಲಿಕಲ್ಲು ಚಂಡಮಾರುತ' : 'Severe Hail Warning',
          bg: '#fee2e2',
          color: '#991b1b',
        };
      default:
        return {
          label: language === 'kn' ? 'ಅನುಕೂಲಕರ ಹವಾಮಾನ' : 'Favorable Weather',
          bg: '#dcfce7',
          color: '#166534',
        };
    }
  };

  return (
    <div style={{ padding: '24px 20px', maxWidth: '850px', margin: '0 auto' }}>
      {/* Title & Action Header */}
      <div
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          marginBottom: '18px',
          flexWrap: 'wrap',
          gap: '12px',
        }}
      >
        <div>
          <h2 style={{ fontSize: '1.6rem', color: 'var(--primary-900)' }}>{t.weatherTitle}</h2>
          <p style={{ color: 'var(--text-muted)', fontSize: '0.92rem' }}>{t.weatherDesc}</p>
        </div>

        <button
          className="btn btn-secondary"
          onClick={handleDetectGPS}
          disabled={loading}
          style={{ minHeight: '44px', padding: '0 14px' }}
        >
          <Navigation size={16} />
          <span>{loading ? 'Locating...' : 'GPS Auto-Detect'}</span>
        </button>
      </div>

      {/* Location Search Bar */}
      <div className="card" style={{ padding: '12px 16px', marginBottom: '20px' }}>
        <form onSubmit={handleSearch} style={{ display: 'flex', gap: '8px' }}>
          <div style={{ position: 'relative', flex: 1 }}>
            <input
              className="form-input"
              style={{ width: '100%', paddingLeft: '38px', minHeight: '44px' }}
              type="text"
              placeholder={
                language === 'kn'
                  ? 'ನಗರ ಅಥವಾ ಜಿಲ್ಲೆಯನ್ನು ಹುಡುಕಿ (ಉದಾ: ಧಾರವಾಡ, ಮಂಡ್ಯ, ಶಿವಮೊಗ್ಗ)...'
                  : 'Search town or district (e.g. Dharwad, Mandya, Shimoga)...'
              }
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
            />
            <Search
              size={18}
              style={{ position: 'absolute', left: '12px', top: '13px', color: 'var(--text-light)' }}
            />
          </div>
          <button
            type="submit"
            className="btn btn-primary"
            style={{ minHeight: '44px', padding: '0 18px' }}
            disabled={isSearching}
          >
            {isSearching ? '...' : language === 'kn' ? 'ಹುಡುಕಿ' : 'Search'}
          </button>
        </form>

        {searchResults.length > 0 && (
          <div style={{ marginTop: '10px', display: 'flex', flexDirection: 'column', gap: '6px' }}>
            {searchResults.map((res, idx) => (
              <div
                key={idx}
                onClick={() => handleSelectLocation(res)}
                style={{
                  padding: '8px 12px',
                  borderRadius: 'var(--radius-sm)',
                  background: 'var(--primary-50)',
                  cursor: 'pointer',
                  fontSize: '0.9rem',
                  display: 'flex',
                  alignItems: 'center',
                  gap: '8px',
                }}
              >
                <MapPin size={16} color="var(--primary-700)" />
                <span style={{ fontWeight: 600 }}>{res.name}</span>
                <span style={{ color: 'var(--text-muted)', fontSize: '0.82rem' }}>
                  {res.state ? `${res.state}, ` : ''}
                  {res.country}
                </span>
              </div>
            ))}
          </div>
        )}
      </div>

      {error && (
        <div className="alert alert-error" style={{ marginBottom: '16px' }}>
          <span>{error}</span>
        </div>
      )}

      {loading && !weatherData && (
        <div style={{ textAlign: 'center', padding: '40px', color: 'var(--text-muted)' }}>
          <div className="spinner" style={{ width: '32px', height: '32px', margin: '0 auto 12px' }} />
          <span>{t.loading}</span>
        </div>
      )}

      {weatherData && (
        <>
          {/* Live Current Weather Card */}
          <div
            className="card"
            style={{
              background: 'linear-gradient(135deg, #0369a1 0%, #0284c7 100%)',
              color: '#ffffff',
              marginBottom: '20px',
              boxShadow: 'var(--shadow-lg)',
            }}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
              <div>
                <div
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: '6px',
                    fontSize: '1rem',
                    opacity: 0.95,
                    marginBottom: '6px',
                  }}
                >
                  <MapPin size={18} />
                  <strong>{weatherData.location_name}</strong>
                </div>
                <div style={{ fontSize: '2.8rem', fontWeight: 800, lineHeight: 1.1 }}>
                  {weatherData.current.temperature.toFixed(1)}°C
                </div>
                <div style={{ fontSize: '1.1rem', fontWeight: 600, marginTop: '4px' }}>
                  {weatherData.current.weather_description}
                </div>
                <div style={{ fontSize: '0.85rem', opacity: 0.85, marginTop: '2px' }}>
                  {language === 'kn'
                    ? `ಅನುಭವಕ್ಕೆ ಬರುವುದು ${weatherData.current.apparent_temperature.toFixed(1)}°C`
                    : `Feels like ${weatherData.current.apparent_temperature.toFixed(1)}°C`}
                </div>
              </div>

              <div
                className="brand-icon-box"
                style={{ width: '70px', height: '70px', background: 'rgba(255,255,255,0.2)' }}
              >
                <CloudSun size={42} color="#ffffff" />
              </div>
            </div>

            <div
              style={{
                display: 'grid',
                gridTemplateColumns: 'repeat(3, 1fr)',
                gap: '12px',
                marginTop: '24px',
                paddingTop: '16px',
                borderTop: '1px solid rgba(255, 255, 255, 0.25)',
              }}
            >
              <div>
                <div
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: '4px',
                    fontSize: '0.82rem',
                    opacity: 0.85,
                  }}
                >
                  <Droplets size={14} /> {language === 'kn' ? 'ಗಾಳಿಯ ತೇವಾಂಶ' : 'Humidity'}
                </div>
                <div style={{ fontWeight: 700, fontSize: '1.2rem' }}>{weatherData.current.humidity}%</div>
              </div>

              <div>
                <div
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: '4px',
                    fontSize: '0.82rem',
                    opacity: 0.85,
                  }}
                >
                  <Wind size={14} /> {language === 'kn' ? 'ಗಾಳಿಯ ವೇಗ' : 'Wind Speed'}
                </div>
                <div style={{ fontWeight: 700, fontSize: '1.2rem' }}>
                  {weatherData.current.wind_speed} km/h
                </div>
              </div>

              <div>
                <div
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    gap: '4px',
                    fontSize: '0.82rem',
                    opacity: 0.85,
                  }}
                >
                  <Thermometer size={14} /> {language === 'kn' ? 'ಪ್ರಸ್ತುತ ಮಳೆ' : 'Precipitation'}
                </div>
                <div style={{ fontWeight: 700, fontSize: '1.2rem' }}>
                  {weatherData.current.precipitation} mm
                </div>
              </div>
            </div>
          </div>

          {usingFallbackLocation && (
            <div role="status" className="voice-notice">
              <span>{GPS_FALLBACK[language] || GPS_FALLBACK.en}</span>
            </div>
          )}

          {/* Day-before rain alert: numbers come straight from the forecast */}
          {weatherData.rain_tomorrow && (
            <div role="alert" className="card rain-alert">
              <strong>🌧️ {RAIN_TITLE[language] || RAIN_TITLE.en}</strong>
              <p style={{ margin: '4px 0 0' }}>{weatherData.rain_tomorrow.message}</p>
            </div>
          )}

          {/* Multilingual Agronomic Adverse Warning Banner */}
          <div
            className="card"
            style={{
              marginBottom: '24px',
              borderLeft: `5px solid ${weatherData.adverse_warning.has_warning ? (weatherData.adverse_warning.severity === 'severe' ? '#dc2626' : '#d97706') : '#16a34a'}`,
              background: weatherData.adverse_warning.has_warning
                ? weatherData.adverse_warning.severity === 'severe'
                  ? '#fef2f2'
                  : '#fffbeb'
                : '#f0fdf4',
            }}
          >
            <div style={{ display: 'flex', gap: '14px', alignItems: 'flex-start' }}>
              {weatherData.adverse_warning.has_warning ? (
                weatherData.adverse_warning.severity === 'severe' ? (
                  <ShieldAlert size={28} color="#dc2626" style={{ flexShrink: 0, marginTop: '2px' }} />
                ) : (
                  <AlertTriangle size={28} color="#d97706" style={{ flexShrink: 0, marginTop: '2px' }} />
                )
              ) : (
                <CheckCircle size={28} color="#16a34a" style={{ flexShrink: 0, marginTop: '2px' }} />
              )}
              <div style={{ flex: 1 }}>
                <div
                  style={{
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'flex-start',
                    flexWrap: 'wrap',
                    gap: '8px',
                    marginBottom: '6px',
                  }}
                >
                  <div style={{ display: 'flex', alignItems: 'center', gap: '8px', flexWrap: 'wrap' }}>
                    <h4
                      style={{
                        margin: 0,
                        fontSize: '1.15rem',
                        fontWeight: 800,
                        color: weatherData.adverse_warning.has_warning
                          ? weatherData.adverse_warning.severity === 'severe'
                            ? '#991b1b'
                            : '#92400e'
                          : '#166534',
                      }}
                    >
                      {weatherData.adverse_warning.title}
                    </h4>
                    {weatherData.adverse_warning.warning_type && (
                      <span
                        className="badge"
                        style={{
                          background: getWarningBadge(weatherData.adverse_warning.warning_type).bg,
                          color: getWarningBadge(weatherData.adverse_warning.warning_type).color,
                          fontWeight: 700,
                        }}
                      >
                        {getWarningBadge(weatherData.adverse_warning.warning_type).label}
                      </span>
                    )}
                  </div>

                  {/* Voice Advisory Button */}
                  <button
                    onClick={handleSpeakAdvisory}
                    style={{
                      background: isSpeaking ? '#dc2626' : '#16a34a',
                      color: 'white',
                      border: 'none',
                      borderRadius: '8px',
                      padding: '6px 14px',
                      fontSize: '12px',
                      fontWeight: 600,
                      display: 'inline-flex',
                      alignItems: 'center',
                      gap: '6px',
                      cursor: 'pointer',
                    }}
                  >
                    {isSpeaking ? <VolumeX size={15} /> : <Volume2 size={15} />}
                    <span>
                      {isSpeaking
                        ? language === 'kn'
                          ? 'ನಿಲ್ಲಿಸಿ'
                          : 'Stop'
                        : language === 'kn'
                          ? 'ಧ್ವನಿಯಲ್ಲಿ ಕೇಳಿ 🔊'
                          : 'Listen 🔊'}
                    </span>
                  </button>
                </div>

                <p style={{ color: '#374151', fontSize: '0.94rem', lineHeight: 1.5, marginBottom: '10px' }}>
                  {weatherData.adverse_warning.description}
                </p>

                {weatherData.adverse_warning.recommendations.length > 0 && (
                  <div
                    style={{
                      marginTop: '10px',
                      background: 'rgba(255,255,255,0.7)',
                      borderRadius: '10px',
                      padding: '10px 14px',
                    }}
                  >
                    <div
                      style={{
                        fontSize: '0.86rem',
                        fontWeight: 700,
                        color: 'var(--text-main)',
                        marginBottom: '6px',
                      }}
                    >
                      {language === 'kn'
                        ? 'ರೈತರಿಗೆ ಶಿಫಾರಸು ಮಾಡಿದ ತುರ್ತು ಕ್ರಮಗಳು:'
                        : 'Recommended Actions for Farmers:'}
                    </div>
                    <ul
                      style={{
                        paddingLeft: '18px',
                        margin: 0,
                        fontSize: '0.88rem',
                        color: '#4b5563',
                        display: 'flex',
                        flexDirection: 'column',
                        gap: '5px',
                      }}
                    >
                      {weatherData.adverse_warning.recommendations.map((rec, rIdx) => (
                        <li key={rIdx}>{rec}</li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            </div>
          </div>

          {/* 7-Day Forecast Grid */}
          <div>
            <h3 style={{ fontSize: '1.25rem', color: 'var(--primary-900)', marginBottom: '12px' }}>
              {language === 'kn' ? '೭ ದಿನಗಳ ಕೃಷಿ ಹವಾಮಾನ ಮುನ್ಸೂಚನೆ' : '7-Day Farm Weather Forecast'}
            </h3>

            <div
              style={{
                display: 'grid',
                gridTemplateColumns: 'repeat(auto-fit, minmax(100px, 1fr))',
                gap: '8px',
              }}
            >
              {weatherData.daily.time.slice(0, 7).map((dateStr, dIdx) => (
                <div
                  key={dIdx}
                  className="card"
                  style={{
                    padding: '12px 8px',
                    textAlign: 'center',
                    background: dIdx === 0 ? 'var(--primary-50)' : '#ffffff',
                    border: dIdx === 0 ? '1.5px solid var(--primary-600)' : '1px solid var(--border-subtle)',
                  }}
                >
                  <div
                    style={{
                      fontSize: '0.78rem',
                      fontWeight: 700,
                      color: dIdx === 0 ? 'var(--primary-800)' : 'var(--text-muted)',
                    }}
                  >
                    {dIdx === 0
                      ? language === 'kn'
                        ? 'ಇಂದು'
                        : 'Today'
                      : new Date(dateStr).toLocaleDateString(language === 'kn' ? 'kn-IN' : undefined, {
                          weekday: 'short',
                        })}
                  </div>
                  <div style={{ fontSize: '0.7rem', color: 'var(--text-light)', marginBottom: '6px' }}>
                    {dateStr.slice(5)}
                  </div>
                  <div style={{ fontSize: '1.05rem', fontWeight: 700, color: 'var(--primary-950)' }}>
                    {weatherData.daily.temperature_2m_max[dIdx]?.toFixed(0)}°
                  </div>
                  <div style={{ fontSize: '0.82rem', color: 'var(--text-light)', marginBottom: '6px' }}>
                    {weatherData.daily.temperature_2m_min[dIdx]?.toFixed(0)}°
                  </div>
                  <div style={{ fontSize: '0.75rem', color: '#0284c7', fontWeight: 600 }}>
                    💧 {weatherData.daily.precipitation_probability_max[dIdx] ?? 0}%
                  </div>
                </div>
              ))}
            </div>
          </div>
        </>
      )}
    </div>
  );
};
