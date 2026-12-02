import React, { useState } from 'react';
import { Flag, X } from 'lucide-react';
import { api } from '../api/client';

export default function ReportErrorModal({ scan, onClose, onSubmitted }) {
  const [errorType, setErrorType] = useState('falso_negativo');
  const [expectedVerdict, setExpectedVerdict] = useState('NO_APTO');
  const [comment, setComment] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  if (!scan) return null;

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setError('');
    try {
      await api.reportError(scan.scan_id, {
        error_type: errorType,
        expected_verdict: expectedVerdict || null,
        comment,
      });
      onSubmitted?.();
      onClose();
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="report-modal-title"
      className="rf-scrim fixed inset-0 z-50 flex items-center justify-center p-4"
    >
      <div className="rf-surface-lead w-full max-w-md bg-paper p-6">
        <div className="flex items-center justify-between gap-2">
          <h3
            id="report-modal-title"
            className="flex items-center gap-2 font-display text-xl font-normal text-ink"
          >
            <Flag className="h-5 w-5 text-danger" aria-hidden="true" />
            Reportar error en lectura
          </h3>
          <button
            type="button"
            onClick={onClose}
            aria-label="Cerrar ventana"
            className="rf-btn-quiet px-2.5"
          >
            <X className="h-4 w-4" aria-hidden="true" />
          </button>
        </div>

        <p className="mt-2 text-sm text-muted">
          Tu reporte alimenta el monitoreo MLOps para mejorar la taxonomía MINSAL y calibrar el
          modelo.
        </p>

        <form onSubmit={handleSubmit} className="mt-5 space-y-4">
          <div>
            <label htmlFor="report-error-type" className="block text-sm font-medium text-ink">
              Tipo de error
            </label>
            <select
              id="report-error-type"
              name="error_type"
              value={errorType}
              onChange={(e) => setErrorType(e.target.value)}
              className="rf-input mt-1.5"
            >
              <option value="falso_negativo">Falso negativo (no detectó un alérgeno real)</option>
              <option value="falso_positivo">Falso positivo (marcó un alérgeno inexistente)</option>
              <option value="ocr_incorrecto">Error de lectura de texto u OCR</option>
              <option value="otro">Otro problema</option>
            </select>
          </div>

          <div>
            <label htmlFor="report-expected" className="block text-sm font-medium text-ink">
              Veredicto esperado
            </label>
            <select
              id="report-expected"
              name="expected_verdict"
              value={expectedVerdict}
              onChange={(e) => setExpectedVerdict(e.target.value)}
              className="rf-input mt-1.5"
            >
              <option value="NO_APTO">No apto</option>
              <option value="PRECAUCION_TRAZAS">Precaución por trazas</option>
              <option value="APTO">Apto</option>
              <option value="BLOQUEADO">Debió bloquearse por mala foto</option>
            </select>
          </div>

          <div>
            <label htmlFor="report-comment" className="block text-sm font-medium text-ink">
              Detalle del ingrediente omitido
            </label>
            <textarea
              id="report-comment"
              name="comment"
              rows={3}
              value={comment}
              onChange={(e) => setComment(e.target.value)}
              placeholder="Ej: La etiqueta decía «caseinato de calcio» en letra pequeña…"
              className="rf-input mt-1.5"
            />
          </div>

          {error && (
            <p role="alert" className="rounded-inner bg-danger-soft px-3 py-2 text-xs text-danger">
              {error}
            </p>
          )}

          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={onClose} className="rf-btn-quiet">
              Cancelar
            </button>
            <button
              type="submit"
              disabled={submitting}
              aria-busy={submitting}
              className="rf-btn"
            >
              {submitting ? 'Enviando…' : 'Enviar reporte'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
