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
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4 backdrop-blur-sm">
      <div className="w-full max-w-md rounded-2xl bg-white p-6 shadow-xl">
        <div className="flex items-center justify-between">
          <h3 className="flex items-center gap-2 text-lg font-bold text-slate-900">
            <Flag className="h-5 w-5 text-rose-600" />
            Reportar error en lectura
          </h3>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <p className="mt-1 text-xs text-slate-500">
          Tu reporte alimenta el monitoreo MLOps para mejorar la taxonomía MINSAL y calibrar el modelo.
        </p>

        <form onSubmit={handleSubmit} className="mt-4 space-y-4">
          <div>
            <label className="block text-sm font-medium text-slate-700">Tipo de error</label>
            <select
              value={errorType}
              onChange={(e) => setErrorType(e.target.value)}
              className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
            >
              <option value="falso_negativo">Falso negativo (no detectó un alérgeno real)</option>
              <option value="falso_positivo">Falso positivo (marcó un alérgeno inexistente)</option>
              <option value="ocr_incorrecto">Error de lectura de texto / OCR</option>
              <option value="otro">Otro problema</option>
            </select>
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-700">
              Veredicto que esperabas
            </label>
            <select
              value={expectedVerdict}
              onChange={(e) => setExpectedVerdict(e.target.value)}
              className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
            >
              <option value="NO_APTO">No Apto</option>
              <option value="PRECAUCION_TRAZAS">Precaución por Trazas</option>
              <option value="APTO">Apto</option>
              <option value="BLOQUEADO">Debió bloquearse por mala foto</option>
            </select>
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-700">
              Detalle (ingrediente o término omitido)
            </label>
            <textarea
              rows={3}
              value={comment}
              onChange={(e) => setComment(e.target.value)}
              placeholder="Ej: La etiqueta decía 'caseinato de calcio' en letra pequeña..."
              className="mt-1 w-full rounded-xl border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
            />
          </div>

          {error && <p className="rounded-lg bg-rose-50 p-2 text-xs text-rose-700">{error}</p>}

          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="rounded-xl border border-slate-200 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
            >
              Cancelar
            </button>
            <button
              type="submit"
              disabled={submitting}
              className="rounded-xl bg-rose-600 px-4 py-2 text-sm font-semibold text-white hover:bg-rose-700 disabled:opacity-50"
            >
              {submitting ? 'Enviando...' : 'Enviar reporte'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
