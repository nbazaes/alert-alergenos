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
      <div className="flex flex-col gap-4 border-b border-rule pb-5 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h1 className="font-display text-2xl font-normal text-ink sm:text-3xl">
            Perfil de alergias e intolerancias
          </h1>
          <p className="mt-1.5 text-base text-ink-2">
            Selecciona tus restricciones dentro de los 14 alérgenos obligatorios MINSAL.
          </p>
        </div>
        <button
          type="button"
          onClick={handleSave}
          disabled={saving}
          aria-busy={saving}
          className="rf-btn shrink-0 self-start sm:self-auto"
        >
          <Save className="h-4 w-4" aria-hidden="true" />
          {saving ? 'Guardando…' : `Guardar (${activeCount})`}
        </button>
      </div>

      {savedMsg && (
        <div
          role="status"
          className="rounded-inner border border-safe-border bg-safe-soft px-4 py-3 text-sm text-safe"
        >
          {savedMsg}
        </div>
      )}
      {error && (
        <div
          role="alert"
          className="rounded-inner border border-danger-border bg-danger-soft px-4 py-3 text-sm text-danger"
        >
          {error}
        </div>
      )}

      {/* Modo estricto en trazas */}
      <label className="flex cursor-pointer items-start gap-3.5 rounded-card border border-caution-border bg-caution-soft p-5">
        <input
          type="checkbox"
          checked={strictTraces}
          onChange={(e) => {
            setStrictTraces(e.target.checked);
            setSavedMsg('');
          }}
          className="mt-1 h-4 w-4 shrink-0 accent-accent"
        />
        <div>
          <div className="flex items-center gap-2 text-sm font-medium text-ink">
            <ShieldAlert className="h-4 w-4 text-caution" aria-hidden="true" />
            Modo estricto ante contaminación cruzada («Puede contener trazas»)
          </div>
          <p className="mt-1 text-sm text-ink-2">
            Marca cualquier advertencia de trazas de tus alérgenos directamente como No apto en vez
            de Precaución por trazas.
          </p>
        </div>
      </label>

      {/* Los 14 alérgenos MINSAL en filas regladas (Refract lanes) */}
      <section className="rf-surface overflow-hidden">
        <ul className="divide-y divide-rule-2">
          {catalog.map((item) => {
            const isChecked = Boolean(selected[item.code]);
            return (
              <li
                key={item.code}
                className={`flex flex-col gap-3 px-5 py-4 transition-colors sm:flex-row sm:items-center sm:justify-between ${
                  isChecked ? 'bg-accent-soft' : ''
                }`}
              >
                <button
                  type="button"
                  onClick={() => toggleAllergen(item.code)}
                  aria-pressed={isChecked}
                  className="flex flex-1 items-start gap-3.5 text-left"
                >
                  <span
                    className={`mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-md border ${
                      isChecked
                        ? 'border-accent bg-accent text-accent-ink'
                        : 'border-muted bg-light'
                    }`}
                  >
                    {isChecked && <Check className="h-3.5 w-3.5" aria-hidden="true" />}
                  </span>
                  <div className="min-w-0">
                    <div className="font-medium text-ink">{item.name_es}</div>
                    <p className="mt-0.5 text-sm text-ink-2">{item.description_es}</p>
                    {item.example_derivatives?.length > 0 && (
                      <p className="mt-1 text-xs text-muted">
                        Derivados ocultos: {item.example_derivatives.join(', ')}
                      </p>
                    )}
                  </div>
                </button>

                {isChecked && (
                  <div
                    role="group"
                    aria-label={`Tipo de restricción para ${item.name_es}`}
                    className="inline-flex shrink-0 items-center gap-1 self-start rounded-pill border border-rule bg-paper-2 p-1 ml-8 sm:ml-0 sm:self-center"
                  >
                    {['alergia', 'intolerancia'].map((sev) => {
                      const activeSev = selected[item.code] === sev;
                      const activeColor =
                        sev === 'alergia'
                          ? 'bg-danger text-accent-ink shadow-card'
                          : 'bg-caution text-accent-ink shadow-card';
                      return (
                        <button
                          key={sev}
                          type="button"
                          onClick={() => setSeverity(item.code, sev)}
                          aria-pressed={activeSev}
                          className={`inline-flex min-h-[34px] items-center gap-1.5 rounded-pill px-3.5 text-xs capitalize whitespace-nowrap transition-colors ${
                            activeSev
                              ? `${activeColor} font-medium`
                              : 'bg-transparent text-muted hover:text-ink'
                          }`}
                        >
                          {activeSev && <Check className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />}
                          {sev}
                        </button>
                      );
                    })}
                  </div>
                )}
              </li>
            );
          })}
        </ul>
      </section>
    </div>
  );
}
