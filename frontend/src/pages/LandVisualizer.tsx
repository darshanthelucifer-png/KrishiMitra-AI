import React, { useState, useEffect } from 'react';
import {
  Compass,
  Layers,
  Sun,
  ShoppingCart,
  Volume2,
  VolumeX,
  Sparkles,
  Camera,
  Upload,
  ArrowRight,
  ShieldCheck,
  RefreshCw,
  MapPin,
  Download,
  AlertTriangle,
  Info,
} from 'lucide-react';
import { useAuth } from '../hooks/useAuth';
import { capturePhoto } from '../capacitor/camera';
import { getCurrentCoordinates } from '../capacitor/geolocation';
import { api } from '../services/api';
import { friendlyError } from '../utils/errors';

interface SoilAnalysis {
  soil_type: string;
  ph_range: string;
  drainage: string;
  organic_carbon: string;
  color_metrics: {
    avg_r: number;
    avg_g: number;
    avg_b: number;
    luminance: number;
  };
}

interface WeatherContext {
  location: string;
  temperature: string;
  humidity: string;
  rain_probability: string;
  suitability_score: string;
}

interface CropItem {
  name: string;
  duration: string;
  expected_yield?: string;
  yield?: string;
  seed_rate?: string;
  spacing?: string;
  est_profit?: string;
  profit?: string;
}

interface ProductRecommendation {
  id: string;
  category: string;
  name: string;
  description: string;
}

interface BlueprintStep {
  step: string;
  detail: string;
}

interface VisualSoilEstimate {
  soil_color_texture: string;
  visible_vegetation: string;
  slope_terrain: string;
  waterlogging_or_cracks: string;
  nearby_water_or_trees: string;
  is_estimate: boolean;
  confidence_score: number;
  soil_test_recommendation: string;
}

interface SoilGridsData {
  source: string;
  ph_h2o: number;
  clay_pct: number;
  sand_pct: number;
  silt_pct: number;
  organic_carbon_g_kg: number;
  is_live_api: boolean;
}

interface ClimateContext {
  location: string;
  season: string;
  temperature_range: string;
  annual_rainfall_mm: number;
  rainfall_trend: string;
  source: string;
}

interface SoilRemedy {
  condition: string;
  action: string;
  dosage: string;
  method: string;
  category: string;
}

interface CropPlanRecommendation {
  rank: number;
  crop: string;
  localized_name: string;
  suitability_score: number;
  sowing_window: string;
  spacing: string;
  fertilizer_schedule: string;
  irrigation_needs: string;
  expected_yield: string;
  estimated_net_profit: string;
  rationale: string;
}

interface BlueprintZone {
  zone_id: string;
  label: string;
  zone_type: string;
  x_m: number;
  y_m: number;
  width_m: number;
  length_m: number;
  color: string;
  crop_name?: string;
  notes?: string;
}

interface FarmBlueprint {
  plot_width_m: number;
  plot_length_m: number;
  total_area_m2: number;
  total_area_acres: number;
  shape: string;
  water_source: string;
  zones: BlueprintZone[];
  svg_blueprint: string;
  svg_data_url: string;
}

interface LandSimulationReport {
  // Phase 4
  visual_estimate?: VisualSoilEstimate;
  soil_data?: SoilGridsData;
  climate?: ClimateContext;
  soil_remedies?: SoilRemedy[];
  ranked_crops?: CropPlanRecommendation[];
  blueprint?: FarmBlueprint;
  decorative_illustration_url?: string;
  assumptions?: string[];
  sources_cited?: string[];
  disclaimer?: string;

  // Legacy
  soil_analysis: SoilAnalysis;
  weather_context: WeatherContext;
  selected_crop: CropItem;
  top_crops: CropItem[];
  before_image_data_url: string;
  after_image_data_url: string;
  recommended_products: ProductRecommendation[];
  blueprint_steps: BlueprintStep[];
}

interface LandVisualizerProps {
  setCurrentTab?: (tab: string) => void;
}

export const LandVisualizer: React.FC<LandVisualizerProps> = () => {
  const { language } = useAuth();
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [latitude, setLatitude] = useState<number>(12.9716);
  const [longitude, setLongitude] = useState<number>(77.5946);
  const [locationName, setLocationName] = useState<string>('Karnataka Agri Zone');

  // Phase 4 Parcel Parameters
  const [plotSizeAcres, setPlotSizeAcres] = useState<number>(2.0);
  const [plotShape, setPlotShape] = useState<string>('rectangular');
  const [waterSource, setWaterSource] = useState<string>('borewell');
  const [season, setSeason] = useState<string>('auto');

  const [loading, setLoading] = useState<boolean>(false);
  const [report, setReport] = useState<LandSimulationReport | null>(null);
  const [activeCropIndex, setActiveCropIndex] = useState<number>(0);
  const [viewMode, setViewMode] = useState<'blueprint' | 'after' | 'before' | 'split'>('blueprint');
  const [isSpeaking, setIsSpeaking] = useState<boolean>(false);

  // Auto-detect GPS coordinates on mount
  useEffect(() => {
    (async () => {
      try {
        const pos = await getCurrentCoordinates();
        setLatitude(pos.latitude);
        setLongitude(pos.longitude);
        setLocationName(`${pos.latitude.toFixed(2)}°N, ${pos.longitude.toFixed(2)}°E`);
      } catch {
        // Fallback default
      }
    })();
  }, []);

  const handleCapturePhoto = async () => {
    try {
      const captured = await capturePhoto();
      if (!captured?.dataUrl) return;

      setPreviewUrl(captured.dataUrl);
      if (captured.blob) {
        setSelectedFile(
          new File([captured.blob], captured.fileName || 'empty_land.jpg', { type: 'image/jpeg' }),
        );
      } else {
        const res = await fetch(captured.dataUrl);
        const blob = await res.blob();
        setSelectedFile(new File([blob], captured.fileName || 'empty_land.jpg', { type: 'image/jpeg' }));
      }
      setReport(null);
    } catch (err: any) {
      console.warn('Camera capture cancelled or failed:', err);
    }
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      setSelectedFile(file);
      const url = URL.createObjectURL(file);
      setPreviewUrl(url);
      setReport(null);
    }
  };

  const handleAnalyze = async (cropIdx = 0) => {
    if (!selectedFile && !previewUrl) {
      alert(
        language === 'kn'
          ? 'ದಯವಿಟ್ಟು ಖಾಲಿ ಜಮೀನಿನ ಫೋಟೋವನ್ನು ಆಯ್ಕೆಮಾಡಿ.'
          : 'Please upload a photo of empty land or soil.',
      );
      return;
    }

    setLoading(true);
    setActiveCropIndex(cropIdx);

    try {
      const formData = new FormData();
      if (selectedFile) {
        formData.append('file', selectedFile);
      } else if (previewUrl) {
        const fetchRes = await fetch(previewUrl);
        const blob = await fetchRes.blob();
        formData.append('file', blob, 'empty_land.jpg');
      }

      formData.append('latitude', latitude.toString());
      formData.append('longitude', longitude.toString());
      formData.append('language', language);
      formData.append('selected_crop_idx', cropIdx.toString());
      formData.append('plot_size_acres', plotSizeAcres.toString());
      formData.append('plot_shape', plotShape);
      formData.append('water_source', waterSource);
      formData.append('season', season);

      const data = await api.upload<LandSimulationReport>('land/visualize', formData);
      setReport(data);
    } catch (err: any) {
      alert(friendlyError(err, language));
    } finally {
      setLoading(false);
    }
  };

  const handleDownloadSVG = () => {
    if (!report?.blueprint?.svg_blueprint) return;
    const blob = new Blob([report.blueprint.svg_blueprint], { type: 'image/svg+xml' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `Farm_Blueprint_${report.blueprint.total_area_acres}Acres.svg`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };

  const handleSpeakGuidance = () => {
    if (!('speechSynthesis' in window) || !report) return;

    if (isSpeaking) {
      window.speechSynthesis.cancel();
      setIsSpeaking(false);
      return;
    }

    window.speechSynthesis.cancel();
    setIsSpeaking(true);

    const emotionalPrefix =
      language === 'kn'
        ? 'ನಮಸ್ಕಾರ ರೈತ ಬಾಂಧವರೇ! ನಿಮ್ಮ ಮಣ್ಣಿನ ಪರೀಕ್ಷೆ ಮತ್ತು ಕೃಷಿ ನೀಲನಕ್ಷೆ ಸಿದ್ಧವಾಗಿದೆ. ನಿಮ್ಮ ಮಣ್ಣು ' +
          report.soil_analysis.soil_type +
          ' ಆಗಿದ್ದು, ' +
          report.selected_crop.name +
          ' ಬೆಳೆಯು ಅತ್ಯುತ್ತಮ ಇಳುವರಿ ನೀಡಲಿದೆ.'
        : language === 'hi'
          ? 'नमस्ते किसान भाई! आपके खेत की मिट्टी की जांच और फार्म ब्लूप्रिंट तैयार है। आपकी मिट्टी ' +
            report.soil_analysis.soil_type +
            ' है और ' +
            report.selected_crop.name +
            ' की फसल सबसे अधिक मुनाफा देगी।'
          : language === 'te'
            ? 'నమస్కారం రైతు సోదరులారా! మీ నేల పరీక్ష మరియు ఫార్మ్ బ్లూప్రింట్ సిద్ధమైంది. మీ నేల ' +
              report.soil_analysis.soil_type +
              ' మరియు ' +
              report.selected_crop.name +
              ' పంట అత్యధిక లాభాన్ని ఇస్తుంది.'
            : 'Hello Farmer! Your soil analysis and farm blueprint are ready. Your soil is classified as ' +
              report.soil_analysis.soil_type +
              ', and ' +
              report.selected_crop.name +
              ' is predicted to deliver your maximum yield.';

    const blueprintText = report.blueprint_steps.map((b) => b.step + ': ' + b.detail).join('. ');
    const fullSpeech = `${emotionalPrefix} ${blueprintText}`;

    const utterance = new SpeechSynthesisUtterance(fullSpeech);
    const langCodes: Record<string, string> = { kn: 'kn-IN', hi: 'hi-IN', te: 'te-IN', en: 'en-IN' };
    utterance.lang = langCodes[language] || 'en-IN';
    utterance.rate = 0.9;
    utterance.pitch = 1.05;

    utterance.onend = () => setIsSpeaking(false);
    utterance.onerror = () => setIsSpeaking(false);
    window.speechSynthesis.speak(utterance);
  };

  return (
    <div style={{ maxWidth: '1100px', margin: '0 auto', padding: '16px' }}>
      {/* Hero Header */}
      <div
        style={{
          background: 'linear-gradient(135deg, #1e3a8a 0%, #15803d 100%)',
          borderRadius: '20px',
          padding: '28px 24px',
          color: 'white',
          boxShadow: '0 10px 25px -5px rgba(21, 128, 61, 0.3)',
          marginBottom: '24px',
          position: 'relative',
          overflow: 'hidden',
        }}
      >
        <div
          style={{
            display: 'inline-flex',
            alignItems: 'center',
            gap: '8px',
            background: 'rgba(255,255,255,0.2)',
            padding: '6px 14px',
            borderRadius: '30px',
            fontSize: '13px',
            fontWeight: 600,
            marginBottom: '12px',
          }}
        >
          <Sparkles size={16} />
          <span>
            {language === 'kn'
              ? 'AI ಭೂಮಿ & ಕೃಷಿ ನೀಲನಕ್ಷೆ ಇಂಜಿನಿಯರಿಂಗ್ (Phase 4)'
              : 'AI Land Analysis & Precision Farm Blueprint Engine'}
          </span>
        </div>
        <h1 style={{ fontSize: '26px', fontWeight: 800, margin: '0 0 8px 0', lineHeight: 1.2 }}>
          {language === 'kn'
            ? 'ಖಾಲಿ ಜಮೀನು ವಿಶ್ಲೇಷಣೆ, ಮಣ್ಣಿನ ಪರೀಕ್ಷೆ & ಕೃಷಿ ನೀಲನಕ್ಷೆ'
            : 'Empty Land Photo to Measured Farm Blueprint'}
        </h1>
        <p style={{ margin: 0, fontSize: '14px', opacity: 0.9, maxWidth: '750px', lineHeight: 1.5 }}>
          {language === 'kn'
            ? 'ನಿಮ್ಮ ಜಮೀನಿನ ಫೋಟೋ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ. AI ಮಣ್ಣಿನ ಗುಣಲಕ್ಷಣ, SoilGrids 2.0 ದತ್ತಾಂಶ, ಹವಾಮಾನ ಹಾಗೂ ನಿಮ್ಮ ಕ್ಷೇತ್ರದ ಅಳತೆಗೆ ತಕ್ಕಂತೆ ಅಳತೆಯುಳ್ಳ SVG ಕೃಷಿ ನೀಲನಕ್ಷೆಯನ್ನು ರೂಪಿಸುತ್ತದೆ!'
            : 'Upload your land photo. Our engine extracts soil colorimetry, retrieves ISRIC SoilGrids 2.0 physics, ranks optimal crops, and renders a strictly measured SVG farm blueprint with drip lines, roadways, and boundary trees.'}
        </p>
      </div>

      {/* Upload & Parcel Config Box */}
      {!report && (
        <div
          style={{
            background: 'white',
            borderRadius: '16px',
            padding: '28px 24px',
            boxShadow: '0 4px 15px rgba(0,0,0,0.06)',
            marginBottom: '24px',
          }}
        >
          {previewUrl ? (
            <div style={{ maxWidth: '420px', margin: '0 auto 20px', textAlign: 'center' }}>
              <img
                src={previewUrl}
                alt="Selected Soil"
                style={{
                  width: '100%',
                  maxHeight: '220px',
                  objectFit: 'cover',
                  borderRadius: '12px',
                  border: '2px solid #22c55e',
                }}
              />
            </div>
          ) : (
            <div
              style={{
                border: '2px dashed #86efac',
                borderRadius: '14px',
                padding: '24px 16px',
                textAlign: 'center',
                background: '#f0fdf4',
                marginBottom: '24px',
              }}
            >
              <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: '10px' }}>
                <div
                  style={{
                    width: '56px',
                    height: '56px',
                    borderRadius: '50%',
                    background: '#dcfce7',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    color: '#16a34a',
                  }}
                >
                  <Layers size={28} />
                </div>
                <h3 style={{ margin: 0, fontSize: '17px', fontWeight: 700, color: '#1f2937' }}>
                  {language === 'kn'
                    ? 'ಖಾಲಿ ಜಮೀನು ಅಥವಾ ಮಣ್ಣಿನ ಫೋಟೋ ಆಯ್ಕೆಮಾಡಿ'
                    : 'Capture or Upload Empty Land Photo'}
                </h3>
                <p style={{ margin: 0, fontSize: '13px', color: '#6b7280' }}>
                  {language === 'kn'
                    ? 'ಕೆಂಪು ಮಣ್ಣು, ಕಪ್ಪು ಹತ್ತಿ ಮಣ್ಣು ಅಥವಾ ಗೋಡು ಮಣ್ಣಿನ ಸ್ಪಷ್ಟ ಚಿತ್ರ ತೆಗೆಯಿರಿ'
                    : 'Supports Red soil, Black cotton, Alluvial, and Sandy loam terrains'}
                </p>
                <div
                  style={{
                    display: 'flex',
                    flexWrap: 'wrap',
                    justifyContent: 'center',
                    gap: '12px',
                    marginTop: '8px',
                  }}
                >
                  <button
                    onClick={handleCapturePhoto}
                    disabled={loading}
                    className="btn btn-primary"
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      gap: '8px',
                      padding: '10px 18px',
                      borderRadius: '10px',
                    }}
                  >
                    <Camera size={16} />
                    <span>{language === 'kn' ? 'ಕ್ಯಾಮೆರಾದಿಂದ ಫೋಟೋ' : 'Take Land Photo'}</span>
                  </button>
                  <label
                    className="btn btn-secondary"
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      gap: '8px',
                      padding: '10px 18px',
                      borderRadius: '10px',
                      cursor: 'pointer',
                    }}
                  >
                    <Upload size={16} />
                    <span>{language === 'kn' ? 'ಗ್ಯಾಲರಿಯಿಂದ ಆಯ್ಕೆ' : 'Upload from Device'}</span>
                    <input
                      type="file"
                      accept="image/*"
                      onChange={handleFileChange}
                      style={{ display: 'none' }}
                    />
                  </label>
                </div>
              </div>
            </div>
          )}

          {/* Plot Parameters Grid */}
          <div
            style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))',
              gap: '16px',
              marginBottom: '24px',
              background: '#f9fafb',
              padding: '18px',
              borderRadius: '14px',
            }}
          >
            {/* Plot Size */}
            <div>
              <label
                style={{
                  display: 'block',
                  fontSize: '13px',
                  fontWeight: 700,
                  color: '#374151',
                  marginBottom: '6px',
                }}
              >
                {language === 'kn' ? 'ಜಮೀನಿನ ವಿಸ್ತೀರ್ಣ (ಎಕರೆಗಳಲ್ಲಿ):' : 'Plot Size (Acres):'}
              </label>
              <input
                type="number"
                step="0.25"
                min="0.25"
                max="50.0"
                value={plotSizeAcres}
                onChange={(e) => setPlotSizeAcres(parseFloat(e.target.value) || 1.0)}
                style={{
                  width: '100%',
                  padding: '10px 12px',
                  borderRadius: '8px',
                  border: '1px solid #d1d5db',
                  fontSize: '14px',
                  fontWeight: 600,
                }}
              />
            </div>

            {/* Plot Shape */}
            <div>
              <label
                style={{
                  display: 'block',
                  fontSize: '13px',
                  fontWeight: 700,
                  color: '#374151',
                  marginBottom: '6px',
                }}
              >
                {language === 'kn' ? 'ಜಮೀನಿನ ಆಕಾರ:' : 'Plot Shape:'}
              </label>
              <select
                value={plotShape}
                onChange={(e) => setPlotShape(e.target.value)}
                style={{
                  width: '100%',
                  padding: '10px 12px',
                  borderRadius: '8px',
                  border: '1px solid #d1d5db',
                  fontSize: '14px',
                }}
              >
                <option value="rectangular">
                  {language === 'kn' ? 'ಆಯತಾಕಾರ (Rectangular - 1.25)' : 'Rectangular (Standard)'}
                </option>
                <option value="square">{language === 'kn' ? 'ಚೌಕಾಕಾರ (Square - 1.0)' : 'Square'}</option>
                <option value="irregular">
                  {language === 'kn' ? 'ವಿಷಮ / ಇಳಿಜಾರು (Irregular / Terraced)' : 'Irregular / Sloped'}
                </option>
              </select>
            </div>

            {/* Water Source */}
            <div>
              <label
                style={{
                  display: 'block',
                  fontSize: '13px',
                  fontWeight: 700,
                  color: '#374151',
                  marginBottom: '6px',
                }}
              >
                {language === 'kn' ? 'ನೀರಿನ ಮೂಲ:' : 'Water Source:'}
              </label>
              <select
                value={waterSource}
                onChange={(e) => setWaterSource(e.target.value)}
                style={{
                  width: '100%',
                  padding: '10px 12px',
                  borderRadius: '8px',
                  border: '1px solid #d1d5db',
                  fontSize: '14px',
                }}
              >
                <option value="borewell">
                  {language === 'kn' ? 'ಕೊಳವೆಬಾವಿ (Borewell & Pump)' : 'Borewell & Pump'}
                </option>
                <option value="farm_pond">{language === 'kn' ? 'ಕೃಷಿ ಹೊಂಡ (Farm Pond)' : 'Farm Pond'}</option>
                <option value="canal">{language === 'kn' ? 'ನಾಲೆ ನೀರಾವರಿ (Canal)' : 'Canal Water'}</option>
                <option value="rainfed">{language === 'kn' ? 'ಮಳೆಯಾಶ್ರಿತ (Rainfed)' : 'Rainfed'}</option>
              </select>
            </div>

            {/* Season */}
            <div>
              <label
                style={{
                  display: 'block',
                  fontSize: '13px',
                  fontWeight: 700,
                  color: '#374151',
                  marginBottom: '6px',
                }}
              >
                {language === 'kn' ? 'ಕೃಷಿ ಹಂಗಾಮು:' : 'Agricultural Season:'}
              </label>
              <select
                value={season}
                onChange={(e) => setSeason(e.target.value)}
                style={{
                  width: '100%',
                  padding: '10px 12px',
                  borderRadius: '8px',
                  border: '1px solid #d1d5db',
                  fontSize: '14px',
                }}
              >
                <option value="auto">
                  {language === 'kn' ? 'ಸ್ವಯಂಚಾಲಿತ ಪತ್ತೆ (Auto-Detect)' : 'Auto-Detect (Current Season)'}
                </option>
                <option value="kharif">
                  {language === 'kn' ? 'ಮುಂಗಾರು (Kharif - Monsoon)' : 'Kharif (Monsoon)'}
                </option>
                <option value="rabi">{language === 'kn' ? 'ಹಿಂಗಾರು (Rabi - Winter)' : 'Rabi (Winter)'}</option>
                <option value="summer">{language === 'kn' ? 'ಬೇಸಿಗೆ (Summer / Zaid)' : 'Summer / Zaid'}</option>
              </select>
            </div>
          </div>

          {/* GPS Location Bar */}
          <div
            style={{
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
              flexWrap: 'wrap',
              gap: '10px',
            }}
          >
            <div
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                gap: '6px',
                background: '#f3f4f6',
                padding: '6px 14px',
                borderRadius: '20px',
                fontSize: '12px',
                color: '#4b5563',
              }}
            >
              <MapPin size={14} color="#16a34a" />
              <span>
                GPS: {latitude.toFixed(4)}, {longitude.toFixed(4)} ({locationName})
              </span>
            </div>

            {previewUrl && (
              <button
                onClick={() => handleAnalyze(0)}
                disabled={loading}
                style={{
                  background: 'linear-gradient(135deg, #16a34a 0%, #15803d 100%)',
                  color: 'white',
                  border: 'none',
                  borderRadius: '12px',
                  padding: '12px 28px',
                  fontSize: '15px',
                  fontWeight: 700,
                  cursor: loading ? 'not-allowed' : 'pointer',
                  boxShadow: '0 4px 12px rgba(22, 163, 74, 0.35)',
                  display: 'inline-flex',
                  alignItems: 'center',
                  gap: '8px',
                }}
              >
                {loading ? (
                  <>
                    <RefreshCw size={16} className="animate-spin" />
                    <span>
                      {language === 'kn' ? 'ಮಣ್ಣು ಮತ್ತು ನೀಲನಕ್ಷೆ ಸಿದ್ಧವಾಗುತ್ತಿದೆ...' : 'Generating Blueprint...'}
                    </span>
                  </>
                ) : (
                  <>
                    <Sparkles size={16} />
                    <span>
                      {language === 'kn' ? 'ಕೃಷಿ ನೀಲನಕ್ಷೆ & ವರದಿ ಪಡೆಯಿರಿ' : 'Generate Farm Blueprint & Report'}
                    </span>
                    <ArrowRight size={16} />
                  </>
                )}
              </button>
            )}
          </div>
        </div>
      )}

      {/* Loading Skeleton */}
      {loading && (
        <div
          style={{
            textAlign: 'center',
            padding: '40px 20px',
            background: 'white',
            borderRadius: '16px',
            marginBottom: '24px',
          }}
        >
          <div
            className="spinner"
            style={{
              width: '40px',
              height: '40px',
              margin: '0 auto 16px',
              borderColor: '#16a34a',
              borderTopColor: 'transparent',
            }}
          />
          <h3 style={{ margin: 0, fontSize: '18px', color: '#1f2937' }}>
            {language === 'kn'
              ? 'ISRIC SoilGrids 2.0 ಹಾಗೂ ಗಣಿತೀಯ ಕೃಷಿ ನೀಲನಕ್ಷೆ ಸಿದ್ಧವಾಗುತ್ತಿದೆ...'
              : 'Querying ISRIC SoilGrids 2.0 & Generating Metric Farm Blueprint...'}
          </h3>
          <p style={{ margin: '8px 0 0', fontSize: '13px', color: '#6b7280' }}>
            {language === 'kn'
              ? 'ಮಣ್ಣಿನ pH, ಮರಳು-ಜೇಡಿ ಪ್ರಮಾಣ ಹಾಗೂ ಹನಿ ನೀರಾವರಿ ಸಾಲುಗಳ ನಿಖರ ಅಳತೆ ಲೆಕ್ಕಹಾಕಲಾಗುತ್ತಿದೆ'
              : 'Calculating metric parcel dimensions, drip laterals, windbreaks & soil remedies'}
          </p>
        </div>
      )}

      {/* Simulation Result Report */}
      {report && (
        <div>
          {/* Action Toolbar */}
          <div
            style={{
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
              flexWrap: 'wrap',
              gap: '12px',
              marginBottom: '16px',
            }}
          >
            <button
              onClick={() => {
                setReport(null);
                setPreviewUrl(null);
              }}
              className="btn btn-secondary"
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '6px',
                fontSize: '13px',
                borderRadius: '10px',
              }}
            >
              <RefreshCw size={14} />
              <span>{language === 'kn' ? 'ಮತ್ತೊಂದು ಜಮೀನು ಪರೀಕ್ಷಿಸಿ' : 'Analyze Another Plot'}</span>
            </button>

            <div style={{ display: 'flex', gap: '10px' }}>
              {report.blueprint && (
                <button
                  onClick={handleDownloadSVG}
                  style={{
                    background: '#0284c7',
                    color: 'white',
                    border: 'none',
                    borderRadius: '10px',
                    padding: '8px 16px',
                    fontSize: '13px',
                    fontWeight: 600,
                    display: 'flex',
                    alignItems: 'center',
                    gap: '6px',
                    cursor: 'pointer',
                  }}
                >
                  <Download size={15} />
                  <span>{language === 'kn' ? 'ನೀಲನಕ್ಷೆ ಡೌನ್‌ಲೋಡ್ (SVG)' : 'Download Blueprint (SVG)'}</span>
                </button>
              )}

              <button
                onClick={handleSpeakGuidance}
                style={{
                  background: isSpeaking ? '#dc2626' : '#22c55e',
                  color: 'white',
                  border: 'none',
                  borderRadius: '10px',
                  padding: '8px 16px',
                  fontSize: '13px',
                  fontWeight: 600,
                  display: 'flex',
                  alignItems: 'center',
                  gap: '8px',
                  cursor: 'pointer',
                  boxShadow: '0 2px 6px rgba(0,0,0,0.1)',
                }}
              >
                {isSpeaking ? <VolumeX size={16} /> : <Volume2 size={16} />}
                <span>
                  {isSpeaking
                    ? language === 'kn'
                      ? 'ಧ್ವನಿ ನಿಲ್ಲಿಸಿ'
                      : 'Stop Audio'
                    : language === 'kn'
                      ? 'ಧ್ವನಿಯಲ್ಲಿ ಕೇಳಿ 🔊'
                      : 'Read Guidance 🔊'}
                </span>
              </button>
            </div>
          </div>

          {/* Mandatory Laboratory Soil Test Advisory Banner */}
          {report.visual_estimate && (
            <div
              style={{
                background: '#fffbeb',
                borderLeft: '5px solid #f59e0b',
                borderRadius: '12px',
                padding: '14px 18px',
                marginBottom: '20px',
                display: 'flex',
                alignItems: 'flex-start',
                gap: '12px',
              }}
            >
              <AlertTriangle size={22} color="#f59e0b" style={{ flexShrink: 0, marginTop: '2px' }} />
              <div>
                <div style={{ fontWeight: 800, fontSize: '14px', color: '#92400e', marginBottom: '2px' }}>
                  {language === 'kn'
                    ? 'ಕಡ್ಡಾಯ ಮಣ್ಣು ಆರೋಗ್ಯ ಕಾರ್ಡ್ (Soil Health Card) ಎಚ್ಚರಿಕೆ:'
                    : 'Mandatory Soil Testing Advisory:'}
                </div>
                <div style={{ fontSize: '13px', color: '#78350f', lineHeight: 1.4 }}>
                  {report.visual_estimate.soil_test_recommendation}
                </div>
              </div>
            </div>
          )}

          {/* Interactive Blueprint & Visualizer Section */}
          <div
            style={{
              background: 'white',
              borderRadius: '18px',
              padding: '20px',
              boxShadow: '0 4px 15px rgba(0,0,0,0.06)',
              marginBottom: '24px',
            }}
          >
            <div
              style={{
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center',
                marginBottom: '14px',
                flexWrap: 'wrap',
                gap: '10px',
              }}
            >
              <div>
                <h3 style={{ margin: 0, fontSize: '18px', fontWeight: 800, color: '#111827' }}>
                  {language === 'kn'
                    ? '📐 ಇಂಜಿನಿಯರಿಂಗ್ ಕೃಷಿ ನೀಲನಕ್ಷೆ & ಬೆಳೆ ವಿನ್ಯಾಸ'
                    : '📐 Measured Farm Blueprint & Field Layout'}
                </h3>
                <span style={{ fontSize: '12px', color: '#6b7280' }}>
                  {report.blueprint
                    ? `${report.blueprint.total_area_acres} Acres (${report.blueprint.plot_width_m}m × ${report.blueprint.plot_length_m}m) — Strict Metric Layout in Meters`
                    : 'Procedural SVG Engineering Blueprint'}
                </span>
              </div>

              {/* View Mode Toggle */}
              <div style={{ display: 'flex', background: '#f3f4f6', borderRadius: '10px', padding: '3px' }}>
                <button
                  onClick={() => setViewMode('blueprint')}
                  style={{
                    background: viewMode === 'blueprint' ? '#16a34a' : 'transparent',
                    color: viewMode === 'blueprint' ? 'white' : '#4b5563',
                    border: 'none',
                    borderRadius: '8px',
                    padding: '6px 14px',
                    fontSize: '12px',
                    fontWeight: 600,
                    cursor: 'pointer',
                  }}
                >
                  📐 {language === 'kn' ? 'ಕೃಷಿ ನೀಲನಕ್ಷೆ' : 'Farm Blueprint'}
                </button>
                <button
                  onClick={() => setViewMode('after')}
                  style={{
                    background: viewMode === 'after' ? '#16a34a' : 'transparent',
                    color: viewMode === 'after' ? 'white' : '#4b5563',
                    border: 'none',
                    borderRadius: '8px',
                    padding: '6px 14px',
                    fontSize: '12px',
                    fontWeight: 600,
                    cursor: 'pointer',
                  }}
                >
                  🌾 {language === 'kn' ? 'ಬೆಳೆ ಸಿಮ್ಯುಲೇಶನ್' : 'Harvest Simulation'}
                </button>
                <button
                  onClick={() => setViewMode('before')}
                  style={{
                    background: viewMode === 'before' ? '#16a34a' : 'transparent',
                    color: viewMode === 'before' ? 'white' : '#4b5563',
                    border: 'none',
                    borderRadius: '8px',
                    padding: '6px 14px',
                    fontSize: '12px',
                    fontWeight: 600,
                    cursor: 'pointer',
                  }}
                >
                  🏜️ {language === 'kn' ? 'ಮೂಲ ಜಮೀನು' : 'Original Land'}
                </button>
                <button
                  onClick={() => setViewMode('split')}
                  style={{
                    background: viewMode === 'split' ? '#16a34a' : 'transparent',
                    color: viewMode === 'split' ? 'white' : '#4b5563',
                    border: 'none',
                    borderRadius: '8px',
                    padding: '6px 14px',
                    fontSize: '12px',
                    fontWeight: 600,
                    cursor: 'pointer',
                  }}
                >
                  ⚖️ {language === 'kn' ? 'ಹೋಲಿಕೆ' : 'Split View'}
                </button>
              </div>
            </div>

            {/* Display View Content */}
            {viewMode === 'blueprint' && report.blueprint ? (
              <div>
                <div
                  style={{
                    width: '100%',
                    borderRadius: '14px',
                    overflow: 'hidden',
                    background: '#18221b',
                    boxShadow: 'inset 0 2px 8px rgba(0,0,0,0.4)',
                    padding: '8px',
                  }}
                >
                  <div dangerouslySetInnerHTML={{ __html: report.blueprint.svg_blueprint }} />
                </div>
                <div
                  style={{
                    marginTop: '10px',
                    fontSize: '12px',
                    color: '#6b7280',
                    display: 'flex',
                    justifyContent: 'space-between',
                    flexWrap: 'wrap',
                  }}
                >
                  <span>✓ Pure Python vector SVG (zero geometric hallucinations, metric scale)</span>
                  <span>Water Infrastructure: {report.blueprint.water_source.toUpperCase()}</span>
                </div>
              </div>
            ) : viewMode === 'split' ? (
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px' }}>
                <div>
                  <div style={{ fontSize: '12px', fontWeight: 700, color: '#6b7280', marginBottom: '6px' }}>
                    🏜️ BEFORE (Empty Soil)
                  </div>
                  <img
                    src={report.before_image_data_url}
                    alt="Before"
                    style={{ width: '100%', height: '280px', objectFit: 'cover', borderRadius: '12px' }}
                  />
                </div>
                <div>
                  <div style={{ fontSize: '12px', fontWeight: 700, color: '#16a34a', marginBottom: '6px' }}>
                    🌾 AFTER ({report.selected_crop.name})
                  </div>
                  <img
                    src={report.after_image_data_url}
                    alt="After"
                    style={{ width: '100%', height: '280px', objectFit: 'cover', borderRadius: '12px' }}
                  />
                </div>
              </div>
            ) : (
              <div
                style={{
                  position: 'relative',
                  width: '100%',
                  height: '360px',
                  borderRadius: '14px',
                  overflow: 'hidden',
                }}
              >
                <img
                  src={viewMode === 'after' ? report.after_image_data_url : report.before_image_data_url}
                  alt="Land Simulation"
                  style={{ width: '100%', height: '100%', objectFit: 'cover' }}
                />
                <div
                  style={{
                    position: 'absolute',
                    bottom: '12px',
                    left: '12px',
                    background: 'rgba(0,0,0,0.75)',
                    backdropFilter: 'blur(6px)',
                    color: 'white',
                    padding: '6px 14px',
                    borderRadius: '20px',
                    fontSize: '12px',
                    fontWeight: 600,
                    display: 'flex',
                    alignItems: 'center',
                    gap: '6px',
                  }}
                >
                  <ShieldCheck size={14} color="#4ade80" />
                  <span>
                    {viewMode === 'after'
                      ? `Decorative Simulation: ${report.selected_crop.name}`
                      : 'Original Barren Land'}
                  </span>
                </div>
              </div>
            )}
          </div>

          {/* Soil Physics & SoilGrids Data Grid */}
          <div
            style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))',
              gap: '16px',
              marginBottom: '24px',
            }}
          >
            {/* Real ISRIC SoilGrids 2.0 Card */}
            <div
              style={{
                background: 'white',
                borderRadius: '16px',
                padding: '20px',
                borderLeft: '5px solid #d97706',
                boxShadow: '0 2px 8px rgba(0,0,0,0.04)',
              }}
            >
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '12px' }}>
                <Layers size={20} color="#d97706" />
                <div>
                  <h4 style={{ margin: 0, fontSize: '16px', fontWeight: 700 }}>
                    {language === 'kn'
                      ? 'ಮಣ್ಣಿನ ಭೌತಿಕ ಗುಣಲಕ್ಷಣ (SoilGrids 2.0)'
                      : 'Soil Physics (ISRIC SoilGrids 2.0)'}
                  </h4>
                  <span style={{ fontSize: '11px', color: '#9ca3af' }}>
                    0-30cm Depth Profile by Coordinates
                  </span>
                </div>
              </div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', fontSize: '13px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <span style={{ color: '#6b7280' }}>{language === 'kn' ? 'ಮಣ್ಣಿನ ವರ್ಗ:' : 'Soil Type:'}</span>
                  <span style={{ fontWeight: 700, color: '#111827' }}>{report.soil_analysis.soil_type}</span>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <span style={{ color: '#6b7280' }}>
                    {language === 'kn' ? 'ಪಿಹೆಚ್ (pH) ಮಟ್ಟ:' : 'pH (H2O):'}
                  </span>
                  <span style={{ fontWeight: 700, color: '#16a34a' }}>
                    {report.soil_data ? `${report.soil_data.ph_h2o} pH` : report.soil_analysis.ph_range}
                  </span>
                </div>
                {report.soil_data && (
                  <>
                    <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                      <span style={{ color: '#6b7280' }}>
                        {language === 'kn' ? 'ಜೇಡಿ ಮಣ್ಣಿನ ಅಂಶ (Clay):' : 'Clay Fraction:'}
                      </span>
                      <span style={{ fontWeight: 600 }}>{report.soil_data.clay_pct}%</span>
                    </div>
                    <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                      <span style={{ color: '#6b7280' }}>
                        {language === 'kn' ? 'ಮರಳು ಅಂಶ (Sand):' : 'Sand Fraction:'}
                      </span>
                      <span style={{ fontWeight: 600 }}>{report.soil_data.sand_pct}%</span>
                    </div>
                    <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                      <span style={{ color: '#6b7280' }}>
                        {language === 'kn' ? 'ಸಾವಯವ ಇಂಗಾಲ (SOC):' : 'Organic Carbon:'}
                      </span>
                      <span style={{ fontWeight: 700, color: '#b45309' }}>
                        {report.soil_data.organic_carbon_g_kg} g/kg
                      </span>
                    </div>
                  </>
                )}
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <span style={{ color: '#6b7280' }}>{language === 'kn' ? 'ಬಸಿದುಹೋಗುವಿಕೆ:' : 'Drainage:'}</span>
                  <span style={{ fontWeight: 600 }}>{report.soil_analysis.drainage}</span>
                </div>
              </div>
            </div>

            {/* Weather & Climate Card */}
            <div
              style={{
                background: 'white',
                borderRadius: '16px',
                padding: '20px',
                borderLeft: '5px solid #0284c7',
                boxShadow: '0 2px 8px rgba(0,0,0,0.04)',
              }}
            >
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '12px' }}>
                <Sun size={20} color="#0284c7" />
                <div>
                  <h4 style={{ margin: 0, fontSize: '16px', fontWeight: 700 }}>
                    {language === 'kn' ? 'ಹವಾಮಾನ & ಮೈಕ್ರೋ-ಕ್ಲೈಮೇಟ್' : 'Micro-Climate & Season'}
                  </h4>
                  <span style={{ fontSize: '11px', color: '#9ca3af' }}>Open-Meteo Verified Forecast</span>
                </div>
              </div>
              <div style={{ display: 'flex', flexDirection: 'column', gap: '8px', fontSize: '13px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <span style={{ color: '#6b7280' }}>{language === 'kn' ? 'ಕೃಷಿ ಹಂಗಾಮು:' : 'Season:'}</span>
                  <span style={{ fontWeight: 700, color: '#15803d' }}>
                    {report.climate ? report.climate.season : 'Kharif'}
                  </span>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <span style={{ color: '#6b7280' }}>
                    {language === 'kn' ? 'ಪ್ರಸ್ತುತ ತಾಪಮಾನ:' : 'Temperature:'}
                  </span>
                  <span style={{ fontWeight: 700, color: '#111827' }}>
                    {report.weather_context.temperature}
                  </span>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <span style={{ color: '#6b7280' }}>
                    {language === 'kn' ? 'ಗಾಳಿಯ ತೇವಾಂಶ:' : 'Relative Humidity:'}
                  </span>
                  <span style={{ fontWeight: 600 }}>{report.weather_context.humidity}</span>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <span style={{ color: '#6b7280' }}>
                    {language === 'kn' ? 'ಮಳೆ ಸಂಭವನೀಯತೆ:' : 'Rain Probability:'}
                  </span>
                  <span style={{ fontWeight: 600, color: '#0284c7' }}>
                    {report.weather_context.rain_probability}
                  </span>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                  <span style={{ color: '#6b7280' }}>
                    {language === 'kn' ? 'ಹವಾಮಾನ ಸೂಕ್ತತೆ:' : 'Climate Match:'}
                  </span>
                  <span style={{ fontWeight: 700, color: '#16a34a' }}>
                    {report.weather_context.suitability_score}
                  </span>
                </div>
              </div>
            </div>
          </div>

          {/* Corrective Soil Remedies & Amendments */}
          {report.soil_remedies && report.soil_remedies.length > 0 && (
            <div
              style={{
                background: 'white',
                borderRadius: '18px',
                padding: '20px',
                boxShadow: '0 4px 15px rgba(0,0,0,0.06)',
                marginBottom: '24px',
              }}
            >
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '8px' }}>
                <ShieldCheck size={22} color="#16a34a" />
                <h3 style={{ margin: 0, fontSize: '18px', fontWeight: 800, color: '#111827' }}>
                  {language === 'kn'
                    ? 'ಮಣ್ಣಿನ ನ್ಯೂನತೆ ಸರಿಪಡಿಸುವ ಕೃಷಿ ಪರಿಹಾರಗಳು (Soil Remedies)'
                    : 'Corrective Soil Remedies & Amendments'}
                </h3>
              </div>
              <p style={{ margin: '0 0 16px 0', fontSize: '13px', color: '#6b7280' }}>
                {language === 'kn'
                  ? 'ನಿಮ್ಮ ಮಣ್ಣಿನ pH ಮತ್ತು ಸಾವಯವ ಅಂಶವನ್ನು ಸಮತೋಲನಗೊಳಿಸಲು ಈ ಕೆಳಗಿನ ಕ್ರಮಗಳನ್ನು ಕೈಗೊಳ್ಳಿ:'
                  : 'Agronomic interventions tailored to soil pH, texture, and organic carbon:'}
              </p>

              <div
                style={{
                  display: 'grid',
                  gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))',
                  gap: '14px',
                }}
              >
                {report.soil_remedies.map((remedy, idx) => (
                  <div
                    key={idx}
                    style={{
                      border: '1px solid #fed7aa',
                      borderRadius: '14px',
                      padding: '16px',
                      background: '#fffaf0',
                    }}
                  >
                    <div
                      style={{
                        display: 'flex',
                        justifyContent: 'space-between',
                        alignItems: 'center',
                        marginBottom: '8px',
                      }}
                    >
                      <span style={{ fontWeight: 800, fontSize: '14px', color: '#9a3412' }}>
                        {remedy.condition}
                      </span>
                      <span
                        style={{
                          fontSize: '11px',
                          background: '#ea580c',
                          color: 'white',
                          padding: '2px 8px',
                          borderRadius: '10px',
                          fontWeight: 600,
                          textTransform: 'uppercase',
                        }}
                      >
                        {remedy.category}
                      </span>
                    </div>
                    <div style={{ fontSize: '13px', fontWeight: 700, color: '#1f2937', marginBottom: '6px' }}>
                      {remedy.action}
                    </div>
                    <div style={{ fontSize: '12px', color: '#4b5563', marginBottom: '6px' }}>
                      <strong>{language === 'kn' ? 'ಪ್ರಮಾಣ:' : 'Dosage:'}</strong> {remedy.dosage}
                    </div>
                    <div style={{ fontSize: '12px', color: '#6b7280', lineHeight: 1.4 }}>
                      <strong>{language === 'kn' ? 'ಬಳಸುವ ವಿಧಾನ:' : 'Application:'}</strong> {remedy.method}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Ranked Crop Plan Options */}
          {report.ranked_crops && report.ranked_crops.length > 0 && (
            <div
              style={{
                background: 'white',
                borderRadius: '18px',
                padding: '20px',
                boxShadow: '0 4px 15px rgba(0,0,0,0.06)',
                marginBottom: '24px',
              }}
            >
              <h3 style={{ margin: '0 0 14px 0', fontSize: '18px', fontWeight: 800, color: '#111827' }}>
                {language === 'kn'
                  ? 'ಶ್ರೇಣೀಕೃತ ಅಧಿಕ ಇಳುವರಿ ಬೆಳೆ ಯೋಜನೆಗಳು (Ranked Crops)'
                  : 'Ranked High-Yield Crop Plan Recommendations'}
              </h3>
              <div
                style={{
                  display: 'grid',
                  gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))',
                  gap: '14px',
                }}
              >
                {report.ranked_crops.map((rc, idx) => (
                  <div
                    key={idx}
                    onClick={() => handleAnalyze(idx)}
                    style={{
                      border: activeCropIndex === idx ? '2px solid #16a34a' : '1px solid #dcfce7',
                      borderRadius: '14px',
                      padding: '16px',
                      cursor: 'pointer',
                      background: activeCropIndex === idx ? '#f0fdf4' : '#fafafa',
                      boxShadow: activeCropIndex === idx ? '0 4px 12px rgba(22, 163, 74, 0.15)' : 'none',
                      transition: 'all 0.2s ease',
                    }}
                  >
                    <div
                      style={{
                        display: 'flex',
                        justifyContent: 'space-between',
                        alignItems: 'center',
                        marginBottom: '8px',
                      }}
                    >
                      <span style={{ fontWeight: 800, fontSize: '15px', color: '#111827' }}>
                        #{rc.rank} {rc.localized_name || rc.crop}
                      </span>
                      <span
                        style={{
                          fontSize: '11px',
                          background: '#16a34a',
                          color: 'white',
                          padding: '2px 8px',
                          borderRadius: '10px',
                          fontWeight: 700,
                        }}
                      >
                        {Math.round(rc.suitability_score * 100)}% Match
                      </span>
                    </div>
                    <div style={{ fontSize: '12px', color: '#374151', marginBottom: '4px' }}>
                      📅 <strong>{language === 'kn' ? 'ಬಿತ್ತನೆ ಸಮಯ:' : 'Sowing Window:'}</strong>{' '}
                      {rc.sowing_window}
                    </div>
                    <div style={{ fontSize: '12px', color: '#374151', marginBottom: '4px' }}>
                      📏 <strong>{language === 'kn' ? 'ಅಂತರ:' : 'Spacing:'}</strong> {rc.spacing}
                    </div>
                    <div style={{ fontSize: '12px', color: '#15803d', fontWeight: 600, marginBottom: '4px' }}>
                      🌾 <strong>{language === 'kn' ? 'ನಿರೀಕ್ಷಿತ ಇಳುವರಿ:' : 'Expected Yield:'}</strong>{' '}
                      {rc.expected_yield}
                    </div>
                    <div style={{ fontSize: '13px', color: '#b45309', fontWeight: 800, marginBottom: '8px' }}>
                      💰 {rc.estimated_net_profit}
                    </div>
                    <div
                      style={{
                        fontSize: '11px',
                        color: '#6b7280',
                        fontStyle: 'italic',
                        borderTop: '1px dashed #e5e7eb',
                        paddingTop: '6px',
                      }}
                    >
                      {rc.rationale}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Sowing Blueprint Steps */}
          <div
            style={{
              background: 'white',
              borderRadius: '18px',
              padding: '20px',
              boxShadow: '0 4px 15px rgba(0,0,0,0.06)',
              marginBottom: '24px',
            }}
          >
            <h3
              style={{
                margin: '0 0 16px 0',
                fontSize: '18px',
                fontWeight: 800,
                color: '#111827',
                display: 'flex',
                alignItems: 'center',
                gap: '8px',
              }}
            >
              <Compass size={20} color="#16a34a" />
              <span>
                {language === 'kn' ? 'ಹಂತ-ಹಂತದ ಕೃಷಿ ನಿರ್ವಹಣೆ ಮಾರ್ಗದರ್ಶಿ' : 'Step-by-Step Agronomy Blueprint'}
              </span>
            </h3>

            <div style={{ display: 'flex', flexDirection: 'column', gap: '14px' }}>
              {report.blueprint_steps.map((b, idx) => (
                <div key={idx} style={{ display: 'flex', gap: '14px', alignItems: 'flex-start' }}>
                  <div
                    style={{
                      width: '32px',
                      height: '32px',
                      borderRadius: '50%',
                      background: '#16a34a',
                      color: 'white',
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'center',
                      fontSize: '14px',
                      fontWeight: 700,
                      flexShrink: 0,
                    }}
                  >
                    {idx + 1}
                  </div>
                  <div>
                    <div style={{ fontWeight: 700, fontSize: '15px', color: '#111827', marginBottom: '4px' }}>
                      {b.step}
                    </div>
                    <div style={{ fontSize: '13px', color: '#4b5563', lineHeight: 1.5 }}>{b.detail}</div>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Recommended Certified Seeds & Fertilizers */}
          {report.recommended_products && report.recommended_products.length > 0 && (
            <div
              style={{
                background: 'white',
                borderRadius: '18px',
                padding: '20px',
                boxShadow: '0 4px 15px rgba(0,0,0,0.06)',
                marginBottom: '24px',
              }}
            >
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '8px' }}>
                <ShoppingCart size={22} color="#16a34a" />
                <h3 style={{ margin: 0, fontSize: '18px', fontWeight: 800, color: '#111827' }}>
                  {language === 'kn'
                    ? 'ಶಿಫಾರಸು ಮಾಡಿದ ಬಿತ್ತನೆ ಬೀಜ ಹಾಗೂ ಸಾವಯವ ಗೊಬ್ಬರಗಳು'
                    : 'Certified Seeds, Bio-Fertilizers & Store Links'}
                </h3>
              </div>
              <p style={{ margin: '0 0 16px 0', fontSize: '13px', color: '#6b7280' }}>
                {language === 'kn'
                  ? 'ಅಧಿಕೃತ ಕೃಷಿ ಮಳಿಗೆಗಳು ಹಾಗೂ ಸರ್ಕಾರಿ ರೈತ ಸಂಪರ್ಕ ಕೇಂದ್ರಗಳಿಂದ ನೇರವಾಗಿ ಖರೀದಿಸಿ:'
                  : 'Direct purchase links from certified agricultural cooperatives and extension centers:'}
              </p>

              <div
                style={{
                  display: 'grid',
                  gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))',
                  gap: '14px',
                }}
              >
                {report.recommended_products.map((prod, idx) => (
                  <div
                    key={idx}
                    style={{
                      border: '1px solid #e5e7eb',
                      borderRadius: '14px',
                      padding: '16px',
                      background: '#fafafa',
                    }}
                  >
                    <div
                      style={{
                        display: 'flex',
                        justifyContent: 'space-between',
                        alignItems: 'flex-start',
                        marginBottom: '6px',
                      }}
                    >
                      <span style={{ fontWeight: 700, fontSize: '14px', color: '#111827' }}>{prod.name}</span>
                      <span
                        style={{
                          fontSize: '11px',
                          background: '#e0f2fe',
                          color: '#0369a1',
                          padding: '2px 8px',
                          borderRadius: '12px',
                          fontWeight: 600,
                        }}
                      >
                        {prod.category}
                      </span>
                    </div>
                    <div style={{ fontSize: '12px', color: '#4b5563' }}>{prod.description}</div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Transparency: Assumptions & Sources Cited */}
          {report.assumptions && report.assumptions.length > 0 && (
            <div
              style={{
                background: '#f8fafc',
                border: '1px solid #e2e8f0',
                borderRadius: '16px',
                padding: '18px',
                marginBottom: '24px',
              }}
            >
              <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '10px' }}>
                <Info size={18} color="#0284c7" />
                <h4 style={{ margin: 0, fontSize: '14px', fontWeight: 700, color: '#334155' }}>
                  {language === 'kn'
                    ? 'ಪಾರದರ್ಶಕತೆ: ಊಹೆಗಳು ಮತ್ತು ಉಲ್ಲೇಖಿತ ಮೂಲಗಳು'
                    : 'Transparency: Modeling Assumptions & Sources Cited'}
                </h4>
              </div>
              <div style={{ fontSize: '12px', color: '#64748b', lineHeight: 1.6, marginBottom: '10px' }}>
                <strong>{language === 'kn' ? 'ಊಹೆಗಳು:' : 'Assumptions:'}</strong>
                <ul style={{ margin: '4px 0 8px 18px', padding: 0 }}>
                  {report.assumptions.map((a, aIdx) => (
                    <li key={aIdx}>{a}</li>
                  ))}
                </ul>
                <strong>{language === 'kn' ? 'ಉಲ್ಲೇಖಿತ ದತ್ತಾಂಶ ಮೂಲಗಳು:' : 'Sources Cited:'}</strong>
                <ul style={{ margin: '4px 0 0 18px', padding: 0 }}>
                  {report.sources_cited?.map((s, sIdx) => (
                    <li key={sIdx}>{s}</li>
                  ))}
                </ul>
              </div>
              <div
                style={{
                  fontSize: '11px',
                  color: '#94a3b8',
                  fontStyle: 'italic',
                  borderTop: '1px solid #e2e8f0',
                  paddingTop: '8px',
                }}
              >
                {report.disclaimer}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};
