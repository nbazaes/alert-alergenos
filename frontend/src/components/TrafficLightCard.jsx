import React from 'react';
import {
  AlertTriangle,
  CheckCircle2,
  Clock,
  Flag,
  ShieldAlert,
  ShieldOff,
} from 'lucide-react';

const VERDICT_STYLES = {
  APTO: {
    container: 'border-safe-border bg-safe-soft text-ink',
    badge: 'bg-safe text-accent-ink',
    title: 'Apto para tu perfil',
    icon: CheckCircle2,
    iconColor: 'text-safe',
  },
  PRECAUCION_TRAZAS: {
    container: 'border-caution-border bg-caution-soft text-ink',
    badge: 'bg-caution text-accent-ink',
    title: 'Precaución por trazas',
    icon: AlertTriangle,
    iconColor: 'text-caution',
  },
  NO_APTO: {
    container: 'border-danger-border bg-danger-soft text-ink',
    badge: 'bg-danger text-accent-ink',
    title: 'No apto — riesgo detectado',
    icon: ShieldAlert,
    iconColor: 'text-danger',
  },
  BLOQUEADO: {
    container: 'border-rule bg-paper-2 text-ink',
    badge: 'bg-ink text-paper',
    title: 'Veredicto bloqueado por guardrail sanitario',
    icon: ShieldOff,
    iconColor: 'text-ink-2',
  },
};

export default function TrafficLightCard({ scan, onReportError }) {
  if (!scan) return null;
  const style = VERDICT_STYLES[scan.verdict] || VERDICT_STYLES.BLOQUEADO;
  const badgeTitle =
    scan.verdict === 'PRECAUCION_TRAZAS' && (scan.summary_es || '').toUpperCase().includes('INTOLERANCIA')
      ? 'Precaución por intolerancia'
      : style.title;
  const Icon = style.icon;
  const latencySec = ((scan.metadata?.latency_ms || 0) / 1000).toFixed(2);
  const confidencePct = Math.round((scan.guardrail?.ocr_confidence || 0) * 100);

  return (
    <section
      aria-live="polite"
      className={`rounded-card border p-6 shadow-cast ${style.container}`}
    >
      <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
        <div className="flex items-start gap-3.5">
          <Icon className={`mt-0.5 h-7 w-7 shrink-0 ${style.iconColor}`} aria-hidden="true" />
          <div className="min-w-0">
            <span
              role="status"
              className={`inline-block rounded-pill px-3 py-1 text-xs font-medium ${style.badge}`}
            >
              {badgeTitle}
            </span>
            {scan.product_label && (
              <h3 className="mt-2 font-display text-xl font-normal text-ink">
                {scan.product_label}
              </h3>
            )}
            <p className="mt-1.5 text-base leading-relaxed text-ink-2">{scan.summary_es}</p>
          </div>
        </div>

        {onReportError && (
          <button
            type="button"
            onClick={() => onReportError(scan)}
            className="rf-btn-quiet shrink-0 self-start"
          >
            <Flag className="h-3.5 w-3.5 text-danger" aria-hidden="true" />
            Reportar error
          </button>
        )}
      </div>

      <dl className="num mt-5 grid grid-cols-2 gap-x-6 gap-y-2 border-t border-rule pt-4 text-xs text-ink-2 sm:grid-cols-5">
        <div>
          <dt className="text-muted">Tiempo</dt>
          <dd className="mt-0.5 flex items-center gap-1 font-medium text-ink">
            <Clock className="h-3.5 w-3.5 text-muted" aria-hidden="true" />
            {latencySec}&nbsp;s ({scan.metadata?.latency_ms}&nbsp;ms)
          </dd>
        </div>
        {scan.status === 'completed' && (
          <div>
            <dt className="text-muted">Confianza</dt>
            <dd className="mt-0.5 font-medium text-ink">{confidencePct}%</dd>
          </div>
        )}
        <div>
          <dt className="text-muted">Nitidez OpenCV</dt>
          <dd className="mt-0.5 font-medium text-ink">
            {scan.guardrail?.sharpness_score ?? 0}
          </dd>
        </div>
        <div>
          <dt className="text-muted">Motor</dt>
          <dd className="mt-0.5 font-medium text-ink">{scan.metadata?.engine_used}</dd>
        </div>
        <div>
          <dt className="text-muted">Taxonomía MINSAL</dt>
          <dd className="mt-0.5 font-medium text-ink">v{scan.metadata?.taxonomy_version}</dd>
        </div>
      </dl>
    </section>
  );
}
