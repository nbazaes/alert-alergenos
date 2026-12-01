import React, { useState } from 'react';
import { ChevronDown, ChevronUp, FlaskConical, Info, ShieldCheck } from 'lucide-react';

const CATEGORY_META = {
  directo: {
    label: 'Ingrediente directo',
    pill: 'bg-rose-100 text-rose-800 border-rose-200',
  },
  derivado_oculto: {
    label: 'Derivado químico oculto',
    pill: 'bg-purple-100 text-purple-800 border-purple-200',
  },
  traza: {
    label: 'Traza / contaminación cruzada',
    pill: 'bg-amber-100 text-amber-800 border-amber-200',
  },
};

export default function AllergenBreakdown({ scan }) {
  const [showRawText, setShowRawText] = useState(false);

  if (!scan || scan.status === 'blocked_low_quality') return null;

  const findings = scan.findings || [];
  const negations = scan.negations_detected || [];

  return (
    <div className="space-y-4">
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="flex items-center justify-between">
          <h4 className="flex items-center gap-2 text-base font-bold text-slate-900">
            <FlaskConical className="h-5 w-5 text-indigo-600" />
            Desglose de ingredientes y alérgenos detectados
          </h4>
          <span className="text-xs font-medium text-slate-500">
            {findings.length} hallazgo{findings.length === 1 ? '' : 's'}
          </span>
        </div>

        {findings.length === 0 ? (
          <p className="mt-3 rounded-xl bg-emerald-50 p-3 text-sm text-emerald-800">
            No se encontraron alérgenos de la lista de 14 obligatorios MINSAL ni derivados ocultos en el texto leído.
          </p>
        ) : (
          <ul className="mt-4 space-y-3">
            {findings.map((item, idx) => {
              const cat = CATEGORY_META[item.category] || CATEGORY_META.directo;
              return (
                <li
                  key={`${item.allergen_code}-${item.matched_term}-${idx}`}
                  className={`rounded-xl border p-3.5 ${
                    item.matches_user_profile
                      ? 'border-rose-300 bg-rose-50/60'
                      : 'border-slate-200 bg-slate-50/70'
                  }`}
                >
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-bold text-slate-900">{item.allergen_name_es}</span>
                    <span className={`rounded-full border px-2.5 py-0.5 text-xs font-semibold ${cat.pill}`}>
                      {cat.label}
                    </span>
                    {item.matches_user_profile ? (
                      <span className="rounded-full bg-rose-600 px-2.5 py-0.5 text-xs font-bold text-white">
                        Afecta tu perfil
                      </span>
                    ) : (
                      <span className="rounded-full bg-slate-200 px-2.5 py-0.5 text-xs font-medium text-slate-700">
                        Fuera de tus restricciones
                      </span>
                    )}
                    <span className="ml-auto text-xs text-slate-500">
                      Confianza: {Math.round(item.confidence * 100)}%
                    </span>
                  </div>

                  <p className="mt-2 text-sm text-slate-800">
                    Término detectado:{' '}
                    <code className="rounded bg-white px-1.5 py-0.5 font-semibold text-slate-900 ring-1 ring-slate-200">
                      {item.matched_term}
                    </code>
                  </p>
                  <p className="mt-1 text-sm text-slate-600">{item.explanation_es}</p>
                  {item.evidence_snippet && (
                    <p className="mt-1.5 text-xs italic text-slate-500">
                      Extracto: “…{item.evidence_snippet}…”
                    </p>
                  )}
                </li>
              );
            })}
          </ul>
        )}

        {negations.length > 0 && (
          <div className="mt-4 rounded-xl border border-emerald-200 bg-emerald-50/70 p-3.5">
            <h5 className="flex items-center gap-1.5 text-xs font-bold uppercase tracking-wide text-emerald-800">
              <ShieldCheck className="h-4 w-4" />
              Negaciones explícitas reconocidas (no generan falsa alarma)
            </h5>
            <div className="mt-2 flex flex-wrap gap-2">
              {negations.map((neg, i) => (
                <span
                  key={`${neg.allergen_code}-${i}`}
                  className="rounded-lg bg-white px-2.5 py-1 text-xs font-medium text-emerald-900 ring-1 ring-emerald-200"
                >
                  {neg.allergen_code}: “{neg.matched_phrase}”
                </span>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Transcripción auditable */}
      <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm">
        <button
          type="button"
          onClick={() => setShowRawText((v) => !v)}
          className="flex w-full items-center justify-between text-left text-sm font-semibold text-slate-700"
        >
          <span className="flex items-center gap-2">
            <Info className="h-4 w-4 text-slate-400" />
            Texto extraído de la etiqueta (auditoría)
          </span>
          {showRawText ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
        </button>
        {showRawText && (
          <pre className="mt-3 whitespace-pre-wrap rounded-xl bg-slate-50 p-3 text-xs leading-relaxed text-slate-700 ring-1 ring-slate-200">
            {scan.raw_ingredients_text || 'Sin texto disponible.'}
          </pre>
        )}
      </div>
    </div>
  );
}
