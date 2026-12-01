import React, { useEffect, useState } from 'react';
import { Clock, Flag, History, RefreshCw } from 'lucide-react';
import { api } from '../api/client';
import AllergenBreakdown from '../components/AllergenBreakdown';
import ReportErrorModal from '../components/ReportErrorModal';

const BADGE_MAP = {
  APTO: 'bg-emerald-100 text-emerald-800 border-emerald-200',
  PRECAUCION_TRAZAS: 'bg-amber-100 text-amber-800 border-amber-200',
  NO_APTO: 'bg-rose-100 text-rose-800 border-rose-200',
  BLOQUEADO: 'bg-slate-200 text-slate-800 border-slate-300',
};

const LABEL_MAP = {
  APTO: 'Apto',
  PRECAUCION_TRAZAS: 'Precaución Trazas',
  NO_APTO: 'No Apto',
  BLOQUEADO: 'Bloqueado (Guardrail)',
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
    <div className="space-y-4">
      <div className="flex items-center justify-between rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <div>
          <h2 className="flex items-center gap-2 text-xl font-bold text-slate-900">
            <History className="h-5 w-5 text-indigo-600" />
            Historial de Escaneos
          </h2>
          <p className="mt-0.5 text-sm text-slate-600">
            Registro persistente de veredictos, latencia, confianza y reportes enviados.
          </p>
        </div>
        <button
          type="button"
          onClick={loadHistory}
          className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
          Actualizar
        </button>
      </div>

      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 p-3 text-sm text-rose-700">
          {error}
        </div>
      )}

      {!loading && scans.length === 0 ? (
        <div className="rounded-2xl border border-dashed border-slate-300 bg-white p-10 text-center text-sm text-slate-500">
          Todavía no tienes escaneos guardados. Ve a la pestaña <strong>Escáner</strong> para analizar tu
          primera etiqueta.
        </div>
      ) : (
        <div className="space-y-3">
          {scans.map((scan) => {
            const isExpanded = expandedId === scan.scan_id;
            return (
              <div
                key={scan.scan_id}
                className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm"
              >
                <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                  <div
                    className="flex-1 cursor-pointer"
                    onClick={() => setExpandedId(isExpanded ? null : scan.scan_id)}
                  >
                    <div className="flex flex-wrap items-center gap-2">
                      <span
                        className={`rounded-full border px-2.5 py-0.5 text-xs font-bold ${
                          BADGE_MAP[scan.verdict] || BADGE_MAP.BLOQUEADO
                        }`}
                      >
                        {LABEL_MAP[scan.verdict] || scan.verdict}
                      </span>
                      <span className="font-semibold text-slate-900">
                        {scan.product_label || 'Envase sin nombre'}
                      </span>
                      {scan.feedback_count > 0 && (
                        <span className="rounded-full bg-rose-50 px-2 py-0.5 text-[11px] font-semibold text-rose-700">
                          {scan.feedback_count} reporte(s)
                        </span>
                      )}
                    </div>
                    <p className="mt-1.5 text-sm text-slate-600">{scan.summary_es}</p>
                    <div className="mt-2 flex flex-wrap items-center gap-3 text-xs text-slate-400">
                      <span>{new Date(scan.created_at).toLocaleString('es-CL')}</span>
                      <span className="inline-flex items-center gap-1">
                        <Clock className="h-3 w-3" />
                        {scan.metadata?.latency_ms} ms
                      </span>
                      <span>Confianza: {Math.round((scan.guardrail?.ocr_confidence || 0) * 100)}%</span>
                    </div>
                  </div>

                  <div className="flex shrink-0 items-center gap-2">
                    <button
                      type="button"
                      onClick={() => setExpandedId(isExpanded ? null : scan.scan_id)}
                      className="rounded-xl border border-slate-200 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                    >
                      {isExpanded ? 'Ocultar' : 'Ver detalle'}
                    </button>
                    <button
                      type="button"
                      onClick={() => setReportScan(scan)}
                      className="inline-flex items-center gap-1 rounded-xl border border-rose-200 bg-rose-50 px-3 py-1.5 text-xs font-semibold text-rose-700 hover:bg-rose-100"
                    >
                      <Flag className="h-3.5 w-3.5" />
                      Reportar
                    </button>
                  </div>
                </div>

                {isExpanded && (
                  <div className="mt-4 border-t border-slate-100 pt-4">
                    <AllergenBreakdown scan={scan} />
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}

      <ReportErrorModal
        scan={reportScan}
        onClose={() => setReportScan(null)}
        onSubmitted={loadHistory}
      />
    </div>
  );
}
