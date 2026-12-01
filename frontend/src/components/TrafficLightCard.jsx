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
    container: 'bg-emerald-50 border-emerald-300 text-emerald-950',
    badge: 'bg-emerald-600 text-white',
    title: 'APTO PARA TU PERFIL',
    icon: CheckCircle2,
    iconColor: 'text-emerald-600',
  },
  PRECAUCION_TRAZAS: {
    container: 'bg-amber-50 border-amber-300 text-amber-950',
    badge: 'bg-amber-500 text-white',
    title: 'PRECAUCIÓN POR TRAZAS',
    icon: AlertTriangle,
    iconColor: 'text-amber-600',
  },
  NO_APTO: {
    container: 'bg-rose-50 border-rose-300 text-rose-950',
    badge: 'bg-rose-600 text-white',
    title: 'NO APTO — RIESGO DETECTADO',
    icon: ShieldAlert,
    iconColor: 'text-rose-600',
  },
  BLOQUEADO: {
    container: 'bg-slate-100 border-slate-400 text-slate-900',
    badge: 'bg-slate-700 text-white',
    title: 'VEREDICTO BLOQUEADO (GUARDRAIL SANITARIO)',
    icon: ShieldOff,
    iconColor: 'text-slate-700',
  },
};

export default function TrafficLightCard({ scan, onReportError }) {
  if (!scan) return null;
  const style = VERDICT_STYLES[scan.verdict] || VERDICT_STYLES.BLOQUEADO;
  const Icon = style.icon;
  const latencySec = ((scan.metadata?.latency_ms || 0) / 1000).toFixed(2);
  const confidencePct = Math.round((scan.guardrail?.ocr_confidence || 0) * 100);

  return (
    <div className={`rounded-2xl border-2 p-5 shadow-sm ${style.container}`}>
      <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
        <div className="flex items-start gap-3">
          <Icon className={`mt-0.5 h-8 w-8 shrink-0 ${style.iconColor}`} />
          <div>
            <span
              className={`inline-block rounded-full px-3 py-0.5 text-xs font-bold tracking-wide ${style.badge}`}
            >
              {style.title}
            </span>
            {scan.product_label && (
              <h3 className="mt-2 text-lg font-bold">{scan.product_label}</h3>
            )}
            <p className="mt-1 text-sm leading-relaxed">{scan.summary_es}</p>
          </div>
        </div>

        {onReportError && (
          <button
            type="button"
            onClick={() => onReportError(scan)}
            className="inline-flex shrink-0 items-center gap-1.5 self-start rounded-lg border border-current/20 bg-white/80 px-3 py-1.5 text-xs font-semibold text-slate-800 transition hover:bg-white"
          >
            <Flag className="h-3.5 w-3.5 text-rose-600" />
            Reportar error
          </button>
        )}
      </div>

      <div className="mt-4 flex flex-wrap items-center gap-3 border-t border-current/10 pt-3 text-xs opacity-80">
        <span className="inline-flex items-center gap-1">
          <Clock className="h-3.5 w-3.5" />
          Tiempo: <strong>{latencySec} s</strong> ({scan.metadata?.latency_ms} ms)
        </span>
        {scan.status === 'completed' && (
          <span>
            Confianza lectura: <strong>{confidencePct}%</strong>
          </span>
        )}
        <span>
          Nitidez OpenCV: <strong>{scan.guardrail?.sharpness_score ?? 0}</strong>
        </span>
        <span>
          Motor: <strong>{scan.metadata?.engine_used}</strong>
        </span>
        <span>
          Taxonomía MINSAL: <strong>v{scan.metadata?.taxonomy_version}</strong>
        </span>
      </div>
    </div>
  );
}
