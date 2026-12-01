import React, { useEffect, useState } from 'react';
import { Activity, BarChart3, CheckCircle2, Clock, RefreshCw, ShieldAlert } from 'lucide-react';
import { api } from '../api/client';

export default function MetricsPage() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadSummary = async () => {
    setLoading(true);
    setError('');
    try {
      const res = await api.getEvaluationSummary();
      setData(res);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadSummary();
  }, []);

  const ops = data?.operational_monitoring;
  const sys = data?.system;
  const golden = data?.golden_dataset_report;

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <div>
          <h2 className="flex items-center gap-2 text-xl font-bold text-slate-900">
            <BarChart3 className="h-5 w-5 text-indigo-600" />
            Evaluación Cuantitativa y Monitoreo MLOps
          </h2>
          <p className="mt-0.5 text-sm text-slate-600">
            Telemetría de producción local y resultados del <em>golden dataset</em> (metas: Recall ≥ 90%,
            Accuracy ≥ 85%, Latencia &lt; 10 s).
          </p>
        </div>
        <button
          type="button"
          onClick={loadSummary}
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

      {sys && (
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
          <div className="rounded-2xl border border-slate-200 bg-white p-4">
            <div className="text-xs font-medium text-slate-500">Motor activo</div>
            <div className="mt-1 text-sm font-bold text-slate-900">{sys.ai_engine_mode}</div>
            <div className="text-[11px] text-slate-400">{sys.gemini_model}</div>
          </div>
          <div className="rounded-2xl border border-slate-200 bg-white p-4">
            <div className="text-xs font-medium text-slate-500">Taxonomía MINSAL</div>
            <div className="mt-1 text-sm font-bold text-slate-900">v{sys.taxonomy_version}</div>
            <div className="text-[11px] text-slate-400">Prompt v{sys.prompt_version}</div>
          </div>
          <div className="rounded-2xl border border-slate-200 bg-white p-4">
            <div className="text-xs font-medium text-slate-500">Latencia media</div>
            <div className="mt-1 flex items-center gap-1 text-sm font-bold text-slate-900">
              <Clock className="h-4 w-4 text-indigo-500" />
              {((ops?.avg_latency_ms || 0) / 1000).toFixed(2)} s
            </div>
            <div className="text-[11px] text-emerald-600">Meta: &lt; 10.0 s</div>
          </div>
          <div className="rounded-2xl border border-slate-200 bg-white p-4">
            <div className="text-xs font-medium text-slate-500">Reportes de error</div>
            <div className="mt-1 flex items-center gap-1 text-sm font-bold text-slate-900">
              <ShieldAlert className="h-4 w-4 text-rose-500" />
              {ops?.total_error_reports ?? 0} ({ops?.false_negative_reports ?? 0} FN)
            </div>
            <div className="text-[11px] text-slate-400">
              Bloqueos guardrail: {ops?.blocked_by_guardrail ?? 0}/{ops?.total_scans ?? 0}
            </div>
          </div>
        </div>
      )}

      {/* Reporte del Golden Dataset */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <h3 className="flex items-center gap-2 text-base font-bold text-slate-900">
          <Activity className="h-5 w-5 text-emerald-600" />
          Resultados del Golden Dataset (25–30 envases reales)
        </h3>

        {!golden ? (
          <div className="mt-3 rounded-xl border border-dashed border-slate-300 bg-slate-50 p-4 text-sm text-slate-600">
            Aún no hay una corrida guardada en <code>evaluation/reports/</code>. Ejecuta:
            <pre className="mt-2 overflow-x-auto rounded-lg bg-slate-900 p-2.5 text-xs text-slate-100">
              python evaluation/run_evaluation.py --dataset evaluation/golden_dataset.template.json --mode text-only
            </pre>
            para evaluar tus envases etiquetados y visualizar Recall, Accuracy y la matriz de confusión aquí.
          </div>
        ) : (
          <div className="mt-4 space-y-4">
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
              <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
                <div className="text-xs font-medium text-slate-500">Recall en Alérgenos</div>
                <div className="mt-1 text-2xl font-extrabold text-slate-900">
                  {(golden.metrics.allergen_recall * 100).toFixed(1)}%
                </div>
                <div
                  className={`mt-1 inline-flex items-center gap-1 text-xs font-semibold ${
                    golden.metrics.allergen_recall >= 0.9 ? 'text-emerald-700' : 'text-rose-700'
                  }`}
                >
                  <CheckCircle2 className="h-3.5 w-3.5" />
                  Meta ≥ 90%
                </div>
              </div>

              <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
                <div className="text-xs font-medium text-slate-500">Accuracy Global Semáforo</div>
                <div className="mt-1 text-2xl font-extrabold text-slate-900">
                  {(golden.metrics.verdict_accuracy * 100).toFixed(1)}%
                </div>
                <div
                  className={`mt-1 inline-flex items-center gap-1 text-xs font-semibold ${
                    golden.metrics.verdict_accuracy >= 0.85 ? 'text-emerald-700' : 'text-rose-700'
                  }`}
                >
                  <CheckCircle2 className="h-3.5 w-3.5" />
                  Meta ≥ 85%
                </div>
              </div>

              <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
                <div className="text-xs font-medium text-slate-500">Tiempo Promedio</div>
                <div className="mt-1 text-2xl font-extrabold text-slate-900">
                  {(golden.metrics.avg_latency_ms / 1000).toFixed(2)} s
                </div>
                <div className="mt-1 text-xs text-slate-500">
                  Evaluado en {golden.total_cases} casos ({golden.evaluation_mode})
                </div>
              </div>
            </div>

            {golden.confusion_matrix && (
              <div className="overflow-x-auto">
                <h4 className="mb-2 text-xs font-bold uppercase tracking-wide text-slate-500">
                  Matriz de Confusión (Real vs Predicho)
                </h4>
                <table className="w-full border-collapse text-left text-xs">
                  <thead>
                    <tr className="border-b border-slate-200 bg-slate-50">
                      <th className="p-2 font-bold text-slate-700">Real \ Predicho</th>
                      {Object.keys(golden.confusion_matrix).map((col) => (
                        <th key={col} className="p-2 font-bold text-slate-700">
                          {col}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {Object.entries(golden.confusion_matrix).map(([rowLabel, cols]) => (
                      <tr key={rowLabel} className="border-b border-slate-100">
                        <td className="p-2 font-semibold text-slate-800">{rowLabel}</td>
                        {Object.entries(cols).map(([colLabel, count]) => (
                          <td
                            key={colLabel}
                            className={`p-2 ${
                              rowLabel === colLabel && count > 0
                                ? 'bg-emerald-50 font-bold text-emerald-800'
                                : count > 0
                                ? 'bg-rose-50 font-semibold text-rose-700'
                                : 'text-slate-400'
                            }`}
                          >
                            {count}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
