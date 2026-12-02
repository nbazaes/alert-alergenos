import React, { useState } from 'react';
import { ChevronDown, ChevronUp, FlaskConical, Info, ShieldCheck } from 'lucide-react';

const CATEGORY_META = {
  directo: {
    label: 'Ingrediente directo',
    pill: 'bg-danger-soft text-danger border-danger-border',
  },
  derivado_oculto: {
    label: 'Derivado químico oculto',
    pill: 'bg-hidden-soft text-hidden border-hidden-border',
  },
  traza: {
    label: 'Traza o contaminación cruzada',
    pill: 'bg-caution-soft text-caution border-caution-border',
  },
};

export default function AllergenBreakdown({ scan }) {
  const [showRawText, setShowRawText] = useState(false);

  if (!scan || scan.status === 'blocked_low_quality') return null;

  const findings = scan.findings || [];
  const negations = scan.negations_detected || [];

  return (
    <div className="space-y-6">
      <section className="rf-surface p-6">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-rule pb-4">
          <h4 className="flex items-center gap-2 font-display text-lg font-normal text-ink">
            <FlaskConical className="h-5 w-5 text-accent" aria-hidden="true" />
            Desglose de ingredientes y alérgenos detectados
          </h4>
          <span className="num text-sm text-muted">
            {findings.length} hallazgo{findings.length === 1 ? '' : 's'}
          </span>
        </div>

        {findings.length === 0 ? (
          <p className="mt-4 text-sm leading-relaxed text-safe">
            No se encontraron alérgenos de la lista de 14 obligatorios MINSAL ni derivados ocultos
            en el texto leído.
          </p>
        ) : (
          <ul className="divide-y divide-rule-2">
            {findings.map((item, idx) => {
              const cat = CATEGORY_META[item.category] || CATEGORY_META.directo;
              return (
                <li
                  key={`${item.allergen_code}-${item.matched_term}-${idx}`}
                  className="py-4 first:pt-4 last:pb-1"
                >
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-medium text-ink">{item.allergen_name_es}</span>
                    <span className={`rounded-pill border px-2.5 py-0.5 text-xs font-medium ${cat.pill}`}>
                      {cat.label}
                    </span>
                    {item.matches_user_profile ? (
                      <span className="rounded-pill bg-danger px-2.5 py-0.5 text-xs font-medium text-accent-ink">
                        Afecta tu perfil
                      </span>
                    ) : (
                      <span className="rounded-pill bg-paper-2 px-2.5 py-0.5 text-xs text-muted">
                        Fuera de tus restricciones
                      </span>
                    )}
                    <span className="num ml-auto text-xs text-muted">
                      Confianza: {Math.round(item.confidence * 100)}%
                    </span>
                  </div>

                  <p className="mt-2 text-sm text-ink-2">
                    Término detectado:{' '}
                    <code className="rounded-md bg-paper-2 px-1.5 py-0.5 text-xs font-medium text-ink">
                      {item.matched_term}
                    </code>
                  </p>
                  <p className="mt-1 text-sm leading-relaxed text-ink-2">{item.explanation_es}</p>
                  {item.evidence_snippet && (
                    <p className="mt-1 text-xs italic text-muted">
                      Extracto: «…{item.evidence_snippet}…»
                    </p>
                  )}
                </li>
              );
            })}
          </ul>
        )}

        {negations.length > 0 && (
          <div className="mt-5 border-t border-rule pt-4">
            <h5 className="flex items-center gap-1.5 text-sm font-medium text-safe">
              <ShieldCheck className="h-4 w-4 shrink-0" aria-hidden="true" />
              Negaciones explícitas reconocidas (no generan falsa alarma)
            </h5>
            <div className="mt-2.5 flex flex-wrap gap-2">
              {negations.map((neg, i) => (
                <span
                  key={`${neg.allergen_code}-${i}`}
                  className="rounded-pill border border-safe-border bg-safe-soft px-3 py-1 text-xs font-medium text-safe"
                >
                  {neg.allergen_code}: «{neg.matched_phrase}»
                </span>
              ))}
            </div>
          </div>
        )}
      </section>

      {/* Transcripción auditable */}
      <div className="border-t border-rule pt-4">
        <button
          type="button"
          onClick={() => setShowRawText((v) => !v)}
          aria-expanded={showRawText}
          className="rf-btn-quiet"
        >
          <Info className="h-4 w-4 text-muted" aria-hidden="true" />
          {showRawText ? 'Ocultar texto extraído' : 'Ver texto extraído'}
          {showRawText ? (
            <ChevronUp className="h-4 w-4" aria-hidden="true" />
          ) : (
            <ChevronDown className="h-4 w-4" aria-hidden="true" />
          )}
        </button>
        {showRawText && (
          <pre className="mt-3 whitespace-pre-wrap rounded-inner bg-paper-2 p-4 text-xs leading-relaxed text-ink-2">
            {scan.raw_ingredients_text || 'Sin texto disponible.'}
          </pre>
        )}
      </div>
    </div>
  );
}
