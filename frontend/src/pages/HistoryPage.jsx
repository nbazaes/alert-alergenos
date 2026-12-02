import React, { useEffect, useState } from 'react';
import { Clock, Flag, RefreshCw } from 'lucide-react';
import { api } from '../api/client';
import AllergenBreakdown from '../components/AllergenBreakdown';
import ReportErrorModal from '../components/ReportErrorModal';

const BADGE_MAP = {
  APTO: 'bg-safe-soft text-safe border-safe-border',
  PRECAUCION_TRAZAS: 'bg-caution-soft text-caution border-caution-border',
  NO_APTO: 'bg-danger-soft text-danger border-danger-border',
  BLOQUEADO: 'bg-paper-2 text-ink-2 border-rule',
};

const LABEL_MAP = {
  APTO: 'Apto',
  PRECAUCION_TRAZAS: 'Precaución trazas',
  NO_APTO: 'No apto',
  BLOQUEADO: 'Bloqueado (guardrail)',
};

export default function HistoryPage() {
  const [scans, setScans] = useState([]);
  const [loading, setLoading] = useState(true);
  const [expandedId, setExpandedId] = useState(null);
  const [reportScan, setReportScan] = useState(null);
  const [error, setError] = useState('');

  const loadHistory = async () => {
    setLoading(true);
    setError('');
    try {
      const data = await api.getHistory(50);
      setScans(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadHistory();
  }, []);

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 border-b border-rule pb-5 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h1 className="font-display text-2xl font-normal text-ink sm:text-3xl">
            Historial de escaneos
          </h1>
          <p className="mt-1.5 text-base text-ink-2">
            Registro persistente de veredictos, latencia, confianza y reportes enviados.
          </p>
        </div>
        <button
          type="button"
          onClick={loadHistory}
          disabled={loading}
          aria-busy={loading}
          className="rf-btn-quiet shrink-0 self-start sm:self-auto"
        >
          <RefreshCw className={`h-4 w-4 ${loading ? 'rf-spin' : ''}`} aria-hidden="true" />
          Actualizar
        </button>
      </div>

      {error && (
        <div
          role="alert"
          className="rounded-inner border border-danger-border bg-danger-soft px-4 py-3 text-sm text-danger"
        >
          {error}
        </div>
      )}

      {!loading && scans.length === 0 ? (
        <div className="rf-well p-10 text-center text-sm text-muted">
          Todavía no tienes escaneos guardados. Ve a la pestaña Escáner para analizar tu primera
          etiqueta.
        </div>
      ) : (
        <section className="rf-surface overflow-hidden">
          <ul className="divide-y divide-rule-2">
            {scans.map((scan) => {
              const isExpanded = expandedId === scan.scan_id;
              return (
                <li key={scan.scan_id} className="p-5">
                  <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
                    <div className="min-w-0 flex-1">
                      <div className="flex flex-wrap items-center gap-2">
                        <span
                          className={`rounded-pill border px-2.5 py-0.5 text-xs font-medium ${
                            BADGE_MAP[scan.verdict] || BADGE_MAP.BLOQUEADO
                          }`}
                        >
                          {LABEL_MAP[scan.verdict] || scan.verdict}
                        </span>
                        <span className="font-medium text-ink">
                          {scan.product_label || 'Envase sin nombre'}
                        </span>
                        {scan.feedback_count > 0 && (
                          <span className="rounded-pill bg-danger-soft px-2.5 py-0.5 text-xs font-medium text-danger">
                            {scan.feedback_count} reporte(s)
                          </span>
                        )}
                      </div>

                      <p className="mt-2 text-sm leading-relaxed text-ink-2">{scan.summary_es}</p>

                      <div className="num mt-2 flex flex-wrap items-center gap-4 text-xs text-muted">
                        <time dateTime={scan.created_at}>
                          {new Date(scan.created_at).toLocaleString('es-CL')}
                        </time>
                        <span className="inline-flex items-center gap-1">
                          <Clock className="h-3.5 w-3.5" aria-hidden="true" />
                          {scan.metadata?.latency_ms}&nbsp;ms
                        </span>
                        <span>
                          Confianza: {Math.round((scan.guardrail?.ocr_confidence || 0) * 100)}%
                        </span>
                      </div>
                    </div>

                    <div className="flex shrink-0 items-center gap-2">
                      <button
                        type="button"
                        onClick={() => setExpandedId(isExpanded ? null : scan.scan_id)}
                        aria-expanded={isExpanded}
                        className="rf-btn-quiet"
                      >
                        {isExpanded ? 'Ocultar' : 'Ver detalle'}
                      </button>
                      <button
                        type="button"
                        onClick={() => setReportScan(scan)}
                        className="rf-btn-danger"
                      >
                        <Flag className="h-3.5 w-3.5" aria-hidden="true" />
                        Reportar
                      </button>
                    </div>
                  </div>

                  {isExpanded && (
                    <div className="mt-5 border-t border-rule pt-5">
                      <AllergenBreakdown scan={scan} />
                    </div>
                  )}
                </li>
              );
            })}
          </ul>
        </section>
      )}

      <ReportErrorModal
        scan={reportScan}
        onClose={() => setReportScan(null)}
        onSubmitted={loadHistory}
      />
    </div>
  );
}
