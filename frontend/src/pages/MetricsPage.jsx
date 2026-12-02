import React, { useEffect, useState } from 'react';
import { RefreshCw } from 'lucide-react';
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
    <div className="space-y-8">
      <div className="flex flex-col gap-4 border-b border-rule pb-5 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h1 className="font-display text-2xl font-normal text-ink sm:text-3xl">
            Evaluación cuantitativa y monitoreo MLOps
          </h1>
          <p className="mt-1.5 text-base text-ink-2">
            Telemetría operacional y resultados del golden dataset (metas: Recall ≥ 90%, Accuracy ≥
            85%, latencia &lt; 10&nbsp;s).
          </p>
        </div>
        <button
          type="button"
          onClick={loadSummary}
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

      {/* Telemetría operacional con divisores de pelo (sin iconos en tiles) */}
      {sys && (
        <section aria-label="Telemetría del sistema" className="rf-surface p-6">
          <dl className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4 lg:gap-0 lg:divide-x lg:divide-rule">
            <div className="lg:pr-6">
              <dt className="text-sm text-muted">Motor activo</dt>
              <dd className="mt-1 font-display text-xl font-normal text-ink">
                {sys.ai_engine_mode}
              </dd>
              <dd className="mt-0.5 text-xs text-muted">{sys.gemini_model}</dd>
            </div>
            <div className="lg:px-6">
              <dt className="text-sm text-muted">Taxonomía MINSAL</dt>
              <dd className="num mt-1 font-display text-xl font-normal text-ink">
                v{sys.taxonomy_version}
              </dd>
              <dd className="num mt-0.5 text-xs text-muted">Prompt v{sys.prompt_version}</dd>
            </div>
            <div className="lg:px-6">
              <dt className="text-sm text-muted">Latencia media</dt>
              <dd className="num mt-1 font-display text-xl font-normal text-ink">
                {((ops?.avg_latency_ms || 0) / 1000).toFixed(2)}&nbsp;s
              </dd>
              <dd className="mt-0.5 text-xs text-safe">Meta: &lt; 10.0&nbsp;s</dd>
            </div>
            <div className="lg:pl-6">
              <dt className="text-sm text-muted">Reportes de error</dt>
              <dd className="num mt-1 font-display text-xl font-normal text-ink">
                {ops?.total_error_reports ?? 0} ({ops?.false_negative_reports ?? 0} FN)
              </dd>
              <dd className="num mt-0.5 text-xs text-muted">
                Bloqueos guardrail: {ops?.blocked_by_guardrail ?? 0}/{ops?.total_scans ?? 0}
              </dd>
            </div>
          </dl>
        </section>
      )}

      {/* Golden dataset: figuras en Funnel Display 300 + tabla horizontal */}
      <section className="space-y-6">
        <h2 className="font-display text-xl font-normal text-ink">
          Resultados del golden dataset (25–30 envases reales)
        </h2>

        {!golden ? (
          <div className="rf-well p-6 text-sm text-ink-2">
            <p>
              Aún no hay una corrida guardada en <code>evaluation/reports/</code>. Ejecuta el script
              de evaluación para visualizar Recall, Accuracy y matriz de confusión:
            </p>
            <pre className="mt-3 overflow-x-auto rounded-inner bg-ink p-3.5 text-xs text-paper">
              python evaluation/run_evaluation.py --dataset evaluation/golden_dataset.template.json --mode text-only
            </pre>
          </div>
        ) : (
          <div className="space-y-6">
            <dl className="rf-surface grid grid-cols-1 gap-6 p-6 sm:grid-cols-3 sm:gap-0 sm:divide-x sm:divide-rule">
              <div className="sm:pr-6">
                <dt className="text-sm text-muted">Recall en alérgenos</dt>
                <dd className="num mt-1 font-display text-3xl font-light text-ink">
                  {(golden.metrics.allergen_recall * 100).toFixed(1)}%
                </dd>
                <dd
                  className={`mt-1 text-xs font-medium ${
                    golden.metrics.allergen_recall >= 0.9 ? 'text-safe' : 'text-danger'
                  }`}
                >
                  Meta ≥ 90%
                </dd>
              </div>

              <div className="sm:px-6">
                <dt className="text-sm text-muted">Accuracy global semáforo</dt>
                <dd className="num mt-1 font-display text-3xl font-light text-ink">
                  {(golden.metrics.verdict_accuracy * 100).toFixed(1)}%
                </dd>
                <dd
                  className={`mt-1 text-xs font-medium ${
                    golden.metrics.verdict_accuracy >= 0.85 ? 'text-safe' : 'text-danger'
                  }`}
                >
                  Meta ≥ 85%
                </dd>
              </div>

              <div className="sm:pl-6">
                <dt className="text-sm text-muted">Tiempo promedio</dt>
                <dd className="num mt-1 font-display text-3xl font-light text-ink">
                  {(golden.metrics.avg_latency_ms / 1000).toFixed(2)}&nbsp;s
                </dd>
                <dd className="num mt-1 text-xs text-muted">
                  Evaluado en {golden.total_cases} casos ({golden.evaluation_mode})
                </dd>
              </div>
            </dl>

            {golden.confusion_matrix && (
              <div className="overflow-x-auto">
                <h3 className="mb-3 text-sm font-medium text-ink">
                  Matriz de confusión (real frente a predicho)
                </h3>
                <table className="rf-table">
                  <thead>
                    <tr>
                      <th scope="col">Real \ Predicho</th>
                      {Object.keys(golden.confusion_matrix).map((col) => (
                        <th key={col} scope="col">
                          {col}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {Object.entries(golden.confusion_matrix).map(([rowLabel, cols]) => (
                      <tr key={rowLabel}>
                        <td className="font-medium text-ink">{rowLabel}</td>
                        {Object.entries(cols).map(([colLabel, count]) => (
                          <td
                            key={colLabel}
                            className={
                              rowLabel === colLabel && count > 0
                                ? 'bg-safe-soft font-medium text-safe'
                                : count > 0
                                ? 'bg-danger-soft font-medium text-danger'
                                : 'text-muted'
                            }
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
      </section>
    </div>
  );
}
