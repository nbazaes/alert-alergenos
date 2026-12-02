import React, { useEffect, useState } from 'react';
import { Check, Loader2, ShieldCheck } from 'lucide-react';

const PIPELINE_STEPS = [
  {
    title: 'Preprocesamiento OpenCV',
    detail: 'Evaluando nitidez, brillo y mejorando contraste (CLAHE) de la etiqueta.',
  },
  {
    title: 'Guardrail sanitario',
    detail: 'Comprobando legibilidad mínima para bloquear fotos borrosas sin adivinar.',
  },
  {
    title: 'Extracción estructurada con IA',
    detail: 'Leyendo ingredientes directos, derivados químicos ocultos, trazas y negaciones.',
  },
  {
    title: 'Cruce con taxonomía MINSAL',
    detail: 'Contrastando hallazgos con los 14 alérgenos obligatorios y tu perfil personal.',
  },
];

export default function AnalysisModal({ open, productLabel }) {
  const [activeStep, setActiveStep] = useState(0);
  const [elapsedMs, setElapsedMs] = useState(0);

  useEffect(() => {
    if (!open) {
      setActiveStep(0);
      setElapsedMs(0);
      return undefined;
    }

    const startedAt = performance.now();
    const timer = window.setInterval(() => {
      const diff = performance.now() - startedAt;
      setElapsedMs(diff);
      if (diff < 600) setActiveStep(0);
      else if (diff < 1300) setActiveStep(1);
      else if (diff < 2600) setActiveStep(2);
      else setActiveStep(3);
    }, 100);

    return () => window.clearInterval(timer);
  }, [open]);

  if (!open) return null;

  const elapsedSec = (elapsedMs / 1000).toFixed(1);

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="analysis-modal-title"
      aria-live="polite"
      className="rf-scrim fixed inset-0 z-50 flex items-center justify-center p-4"
    >
      <div className="rf-surface-lead w-full max-w-lg bg-paper p-6 sm:p-7">
        <div className="flex items-start justify-between gap-4 border-b border-rule pb-4">
          <div className="flex items-start gap-3">
            <ShieldCheck className="mt-0.5 h-6 w-6 shrink-0 text-accent" aria-hidden="true" />
            <div>
              <h2
                id="analysis-modal-title"
                className="font-display text-xl font-normal text-ink"
              >
                Analizando etiqueta
              </h2>
              <p className="mt-0.5 text-sm text-muted">
                {productLabel?.trim()
                  ? productLabel.trim()
                  : 'Ejecutando pipeline controlado de seguridad alimentaria'}
              </p>
            </div>
          </div>
          <span className="num shrink-0 rounded-pill bg-accent-soft px-3 py-1 text-xs font-medium text-accent-hi">
            {elapsedSec}&nbsp;s
          </span>
        </div>

        <ol className="mt-5 space-y-4">
          {PIPELINE_STEPS.map((step, idx) => {
            const isDone = idx < activeStep;
            const isCurrent = idx === activeStep;
            return (
              <li key={step.title} className="flex items-start gap-3.5">
                <span
                  className={`mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-pill border text-xs font-medium ${
                    isDone
                      ? 'border-safe bg-safe text-accent-ink'
                      : isCurrent
                      ? 'border-accent bg-accent-soft text-accent-hi'
                      : 'border-rule bg-paper-2 text-muted'
                  }`}
                >
                  {isDone ? (
                    <Check className="h-3.5 w-3.5" aria-hidden="true" />
                  ) : isCurrent ? (
                    <Loader2 className="rf-spin h-3.5 w-3.5" aria-hidden="true" />
                  ) : (
                    idx + 1
                  )}
                </span>
                <div className="min-w-0">
                  <div
                    className={`text-sm font-medium ${
                      isDone || isCurrent ? 'text-ink' : 'text-muted'
                    }`}
                  >
                    {step.title}
                  </div>
                  <p className="mt-0.5 text-xs leading-relaxed text-ink-2">{step.detail}</p>
                </div>
              </li>
            );
          })}
        </ol>

        <p className="mt-6 border-t border-rule pt-3 text-xs text-muted">
          Si la foto está borrosa o con reflejos, el guardrail detendrá el veredicto para evitar
          falsos negativos.
        </p>
      </div>
    </div>
  );
}
