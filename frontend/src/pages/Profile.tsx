import React, { useState, useEffect } from 'react';
import {
  User,
  MapPin,
  Phone,
  Trash2,
  Edit3,
  Plus,
  CheckCircle2,
  AlertCircle,
  Navigation,
} from 'lucide-react';
import { farmerService } from '../services/farmerService';
import { getCurrentCoordinates } from '../capacitor/geolocation';
import { useAuth } from '../hooks/useAuth';
import { translations } from '../utils/translations';
import type { Farmer, FarmerCreate } from '../types';
import { friendlyError } from '../utils/errors';

export const Profile: React.FC = () => {
  const { language, user, isAuthenticated } = useAuth();
  const t = translations[language];

  const [farmers, setFarmers] = useState<Farmer[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  // Form state for creating or editing
  const [editingId, setEditingId] = useState<number | null>(null);
  const [name, setName] = useState('');
  const [phone, setPhone] = useState(user?.phone || '');
  const [preferredLang, setPreferredLang] = useState(language);
  const [latitude, setLatitude] = useState<string>('');
  const [longitude, setLongitude] = useState<string>('');
  const [isDetectingLocation, setIsDetectingLocation] = useState(false);

  const fetchFarmers = async () => {
    setLoading(true);
    setError(null);
    try {
      const list = await farmerService.listFarmers();
      setFarmers(list);
    } catch (err: any) {
      setError(friendlyError(err, language));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchFarmers();
  }, []);

  const handleDetectGPS = async () => {
    setIsDetectingLocation(true);
    setError(null);
    try {
      const coords = await getCurrentCoordinates();
      setLatitude(coords.latitude.toString());
      setLongitude(coords.longitude.toString());
      setSuccess('GPS location detected successfully!');
      setTimeout(() => setSuccess(null), 3000);
    } catch (err: any) {
      setError(err.message || 'Could not obtain GPS location.');
    } finally {
      setIsDetectingLocation(false);
    }
  };

  const handleSaveFarmer = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSuccess(null);

    const payload: FarmerCreate = {
      name,
      phone,
      language: preferredLang,
      latitude: latitude ? parseFloat(latitude) : null,
      longitude: longitude ? parseFloat(longitude) : null,
      owner_id: user?.id || null,
    };

    try {
      if (editingId) {
        await farmerService.updateFarmer(editingId, payload);
        setSuccess('Farmer profile updated successfully!');
      } else {
        await farmerService.createFarmer(payload);
        setSuccess('New farmer profile created successfully!');
      }

      // Reset form
      setEditingId(null);
      setName('');
      setPhone(user?.phone || '');
      setLatitude('');
      setLongitude('');
      fetchFarmers();
      setTimeout(() => setSuccess(null), 3500);
    } catch (err: any) {
      setError(friendlyError(err, language));
    }
  };

  const handleEditClick = (farmer: Farmer) => {
    setEditingId(farmer.id);
    setName(farmer.name);
    setPhone(farmer.phone);
    setPreferredLang(farmer.language as any);
    setLatitude(farmer.latitude ? farmer.latitude.toString() : '');
    setLongitude(farmer.longitude ? farmer.longitude.toString() : '');
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  const handleDeleteClick = async (id: number) => {
    if (!window.confirm('Are you sure you want to delete this farmer profile?')) return;
    try {
      await farmerService.deleteFarmer(id);
      setFarmers((prev) => prev.filter((f) => f.id !== id));
      setSuccess('Farmer profile removed.');
      setTimeout(() => setSuccess(null), 3000);
    } catch (err: any) {
      setError(friendlyError(err, language));
    }
  };

  const handleCancelEdit = () => {
    setEditingId(null);
    setName('');
    setPhone(user?.phone || '');
    setLatitude('');
    setLongitude('');
  };

  return (
    <div style={{ padding: '20px' }}>
      {/* Header */}
      <div style={{ marginBottom: '20px' }}>
        <h2 style={{ fontSize: '1.6rem', color: 'var(--primary-900)' }}>{t.navProfile}</h2>
        <p style={{ color: 'var(--text-muted)', fontSize: '0.92rem' }}>
          Manage your farm identity, preferred regional dialect, and GPS coordinates for precision advisory.
        </p>
      </div>

      {success && (
        <div className="alert alert-success">
          <CheckCircle2 size={18} />
          <span>{success}</span>
        </div>
      )}

      {error && (
        <div className="alert alert-error">
          <AlertCircle size={18} />
          <span>{error}</span>
        </div>
      )}

      {/* Farmer Form (Create or Edit) */}
      <div className="card" style={{ marginBottom: '28px' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '16px' }}>
          <div className="brand-icon-box" style={{ width: '36px', height: '36px' }}>
            {editingId ? <Edit3 size={18} /> : <Plus size={18} />}
          </div>
          <h3 style={{ fontSize: '1.2rem' }}>{editingId ? t.editProfile : t.createProfile}</h3>
        </div>

        <form onSubmit={handleSaveFarmer}>
          <div className="grid-2" style={{ padding: 0 }}>
            <div className="form-group">
              <label className="form-label">{t.farmerName}</label>
              <input
                className="form-input"
                type="text"
                placeholder="e.g. Basavaraj Patil"
                value={name}
                onChange={(e) => setName(e.target.value)}
                required
              />
            </div>

            <div className="form-group">
              <label className="form-label">{t.phoneNumber}</label>
              <input
                className="form-input"
                type="tel"
                placeholder="e.g. 9876543210"
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
                required
              />
            </div>
          </div>

          <div className="grid-2" style={{ padding: 0 }}>
            <div className="form-group">
              <label className="form-label">{t.preferredLanguage}</label>
              <select
                className="form-input"
                value={preferredLang}
                onChange={(e) => setPreferredLang(e.target.value as any)}
              >
                <option value="kn">ಕನ್ನಡ (Kannada)</option>
                <option value="hi">हिंदी (Hindi)</option>
                <option value="te">తెలుగు (Telugu)</option>
                <option value="en">English</option>
              </select>
            </div>

            <div className="form-group">
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <label className="form-label">{t.gpsLocation}</label>
                <button
                  type="button"
                  onClick={handleDetectGPS}
                  disabled={isDetectingLocation}
                  style={{
                    background: 'none',
                    border: 'none',
                    color: 'var(--primary-700)',
                    fontWeight: 600,
                    fontSize: '0.82rem',
                    cursor: 'pointer',
                    display: 'flex',
                    alignItems: 'center',
                    gap: '4px',
                    padding: '4px 0',
                  }}
                >
                  <Navigation size={14} />
                  {isDetectingLocation ? 'Locating...' : t.detectLocation}
                </button>
              </div>

              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '8px' }}>
                <input
                  className="form-input"
                  type="number"
                  step="any"
                  placeholder="Latitude"
                  value={latitude}
                  onChange={(e) => setLatitude(e.target.value)}
                />
                <input
                  className="form-input"
                  type="number"
                  step="any"
                  placeholder="Longitude"
                  value={longitude}
                  onChange={(e) => setLongitude(e.target.value)}
                />
              </div>
            </div>
          </div>

          <div style={{ display: 'flex', gap: '10px', marginTop: '12px' }}>
            <button type="submit" className="btn btn-primary" style={{ flex: 1 }}>
              {editingId ? t.save : t.createProfile}
            </button>
            {editingId && (
              <button type="button" className="btn btn-secondary" onClick={handleCancelEdit}>
                {t.cancel}
              </button>
            )}
          </div>
        </form>
      </div>

      {/* Profiles List */}
      <div>
        <h3 style={{ fontSize: '1.25rem', marginBottom: '14px', color: 'var(--primary-900)' }}>
          Registered Farmers ({farmers.length})
        </h3>

        {loading ? (
          <div style={{ padding: '30px', textAlign: 'center', color: 'var(--text-muted)' }}>{t.loading}</div>
        ) : farmers.length === 0 ? (
          <div className="card" style={{ textAlign: 'center', padding: '36px', color: 'var(--text-muted)' }}>
            <User size={36} style={{ margin: '0 auto 12px', opacity: 0.4 }} />
            <p>{t.noProfilesYet}</p>
          </div>
        ) : (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
            {farmers.map((f) => (
              <div key={f.id} className="card card-hover" style={{ padding: '18px 20px' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '8px', marginBottom: '6px' }}>
                      <h4 style={{ fontSize: '1.1rem', color: 'var(--primary-950)' }}>{f.name}</h4>
                      <span className="badge badge-green">{f.language.toUpperCase()}</span>
                      {f.owner_id && isAuthenticated && f.owner_id === user?.id && (
                        <span className="badge badge-gold">My Profile</span>
                      )}
                    </div>

                    <div
                      style={{
                        display: 'flex',
                        flexWrap: 'wrap',
                        gap: '16px',
                        fontSize: '0.88rem',
                        color: 'var(--text-muted)',
                      }}
                    >
                      <span style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
                        <Phone size={14} /> {f.phone}
                      </span>
                      {f.latitude != null && f.longitude != null && (
                        <span style={{ display: 'flex', alignItems: 'center', gap: '4px' }}>
                          <MapPin size={14} /> {f.latitude}, {f.longitude}
                        </span>
                      )}
                    </div>
                  </div>

                  <div style={{ display: 'flex', gap: '8px' }}>
                    <button
                      className="btn btn-secondary"
                      style={{ minHeight: '44px', minWidth: '44px', padding: '0 12px' }}
                      onClick={() => handleEditClick(f)}
                      title={t.editProfile}
                    >
                      <Edit3 size={16} />
                    </button>
                    <button
                      className="btn btn-danger"
                      style={{ minHeight: '44px', minWidth: '44px', padding: '0 12px' }}
                      onClick={() => handleDeleteClick(f.id)}
                      title={t.delete}
                    >
                      <Trash2 size={16} />
                    </button>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
