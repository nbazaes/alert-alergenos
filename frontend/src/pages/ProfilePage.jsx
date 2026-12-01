import React, { useEffect, useState } from 'react';
import { Check, Save, ShieldAlert } from 'lucide-react';
import { api } from '../api/client';
import { useAuth } from '../context/AuthContext';

export default function ProfilePage() {
  const { profile, catalog, setProfile } = useAuth();
  const [selected, setSelected] = useState({});
  const [strictTraces, setStrictTraces] = useState(false);
  const [saving, setSaving] = useState(false);
  const [savedMsg, setSavedMsg] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    if (profile) {
      const map = {};
      for (const r of profile.restrictions || []) {
        map[r.allergen_code] = r.severity || 'alergia';
      }
      setSelected(map);
      setStrictTraces(Boolean(profile.strict_traces));
    }
  }, [profile]);

  const toggleAllergen = (code) => {
    setSavedMsg('');
    setSelected((prev) => {
      const next = { ...prev };
      if (next[code]) {
        delete next[code];
      } else {
        next[code] = 'alergia';
      }
      return next;
    });
  };

  const setSeverity = (code, severity) => {
    setSavedMsg('');
    setSelected((prev) => ({ ...prev, [code]: severity }));
  };

  const handleSave = async () => {
    setSaving(true);
    setError('');
    setSavedMsg('');
    try {
      const restrictions = Object.entries(selected).map(([allergen_code, severity]) => ({
        allergen_code,
        severity,
      }));
      const updated = await api.updateProfile({
        strict_traces: strictTraces,
        restrictions,
      });
      setProfile(updated);
      setSavedMsg('Perfil de alergias guardado correctamente.');
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  };

  const activeCount = Object.keys(selected).length;

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-xl font-bold text-slate-900">Perfil de Alergias e Intolerancias</h2>
          <p className="mt-1 text-sm text-slate-600">
            Selecciona tus restricciones dentro de los <strong>14 alérgenos obligatorios MINSAL</strong>.
            El semáforo evaluará cada etiqueta automáticamente según este perfil.
          </p>
        </div>
        <button
          type="button"
          onClick={handleSave}
          disabled={saving}
          className="inline-flex items-center justify-center gap-2 rounded-xl bg-indigo-600 px-5 py-2.5 text-sm font-bold text-white shadow-sm transition hover:bg-indigo-700 disabled:opacity-50"
        >
          <Save className="h-4 w-4" />
          {saving ? 'Guardando...' : `Guardar (${activeCount})`}
        </button>
      </div>

      {savedMsg && (
        <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-3 text-sm font-medium text-emerald-800">
          {savedMsg}
        </div>
      )}
      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 p-3 text-sm font-medium text-rose-700">
          {error}
        </div>
      )}

      {/* Modo estricto en trazas */}
      <label className="flex cursor-pointer items-start gap-3 rounded-2xl border border-amber-200 bg-amber-50/70 p-4">
        <input
          type="checkbox"
          checked={strictTraces}
          onChange={(e) => {
            setStrictTraces(e.target.checked);
            setSavedMsg('');
          }}
          className="mt-1 h-4 w-4 rounded border-amber-400 text-indigo-600 focus:ring-indigo-500"
        />
        <div>
          <div className="flex items-center gap-1.5 text-sm font-bold text-amber-950">
            <ShieldAlert className="h-4 w-4 text-amber-600" />
            Modo estricto ante contaminación cruzada (“Puede contener trazas”)
          </div>
          <p className="mt-0.5 text-xs text-amber-900/80">
            Si lo activas, cualquier advertencia de trazas de tus alérgenos se marcará directamente en{' '}
            <strong>ROJO (No Apto)</strong> en vez de amarillo (Precaución por Trazas). Recomendado para
            alergias severas o anafilaxia.
          </p>
        </div>
      </label>

      {/* Grilla de los 14 alérgenos */}
      <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
        {catalog.map((item) => {
          const isChecked = Boolean(selected[item.code]);
          return (
            <div
              key={item.code}
              className={`rounded-2xl border p-4 transition ${
                isChecked
                  ? 'border-indigo-400 bg-indigo-50/60 ring-1 ring-indigo-300'
                  : 'border-slate-200 bg-white hover:border-slate-300'
              }`}
            >
              <div className="flex items-start justify-between gap-3">
                <button
                  type="button"
                  onClick={() => toggleAllergen(item.code)}
                  className="flex flex-1 items-start gap-3 text-left"
                >
                  <span
                    className={`mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-md border ${
                      isChecked
                        ? 'border-indigo-600 bg-indigo-600 text-white'
                        : 'border-slate-300 bg-white'
                    }`}
                  >
                    {isChecked && <Check className="h-3.5 w-3.5" />}
                  </span>
                  <div>
                    <div className="font-bold text-slate-900">{item.name_es}</div>
                    <p className="mt-0.5 text-xs text-slate-600">{item.description_es}</p>
                    {item.example_derivatives?.length > 0 && (
                      <p className="mt-1.5 text-[11px] text-slate-500">
                        Derivados ocultos:{' '}
                        <span className="font-medium text-slate-700">
                          {item.example_derivatives.join(', ')}
                        </span>
                      </p>
                    )}
                  </div>
                </button>
              </div>

              {isChecked && (
                <div className="mt-3 flex items-center gap-2 border-t border-indigo-200/70 pt-2.5 text-xs">
                  <span className="font-medium text-slate-600">Tipo:</span>
                  {['alergia', 'intolerancia'].map((sev) => (
                    <button
                      key={sev}
                      type="button"
                      onClick={() => setSeverity(item.code, sev)}
                      className={`rounded-full px-2.5 py-0.5 font-semibold capitalize transition ${
                        selected[item.code] === sev
                          ? 'bg-indigo-600 text-white'
                          : 'bg-white text-slate-600 ring-1 ring-slate-200'
                      }`}
                    >
                      {sev}
                    </button>
                  ))}
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
