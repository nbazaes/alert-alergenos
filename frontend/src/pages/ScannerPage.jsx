import React, { useRef, useState } from 'react';
import { Camera, Loader2, RotateCcw, Sparkles, Upload } from 'lucide-react';
import { api } from '../api/client';
import { useAuth } from '../context/AuthContext';
import TrafficLightCard from '../components/TrafficLightCard';
import AllergenBreakdown from '../components/AllergenBreakdown';
import ReportErrorModal from '../components/ReportErrorModal';

export default function ScannerPage({ onNavigateProfile }) {
  const { profile } = useAuth();
  const fileInputRef = useRef(null);
  const cameraInputRef = useRef(null);

  const [selectedFile, setSelectedFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState('');
  const [productLabel, setProductLabel] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState(null);
  const [reportScan, setReportScan] = useState(null);
  const [reportSuccess, setReportSuccess] = useState(false);

  const handleFilePicked = (file) => {
    if (!file) return;
    setSelectedFile(file);
    setPreviewUrl(URL.createObjectURL(file));
    setResult(null);
    setError('');
    setReportSuccess(false);
  };

  const handleAnalyze = async () => {
    if (!selectedFile) return;
    setLoading(true);
    setError('');
    setReportSuccess(false);
    try {
      const data = await api.analyzeScan(selectedFile, productLabel);
      setResult(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleReset = () => {
    setSelectedFile(null);
    setPreviewUrl('');
    setProductLabel('');
    setResult(null);
    setError('');
    setReportSuccess(false);
    if (fileInputRef.current) fileInputRef.current.value = '';
    if (cameraInputRef.current) cameraInputRef.current.value = '';
  };

  const restrictionsCount = profile?.restrictions?.length || 0;

  return (
    <div className="space-y-6">
      {restrictionsCount === 0 && (
        <div className="flex flex-col items-start justify-between gap-3 rounded-2xl border border-amber-300 bg-amber-50 p-4 sm:flex-row sm:items-center">
          <p className="text-sm text-amber-950">
            <strong>Aún no configuras tus alergias.</strong> Selecciona tus restricciones MINSAL para
            recibir un semáforo personalizado.
          </p>
          <button
            type="button"
            onClick={onNavigateProfile}
            className="shrink-0 rounded-xl bg-amber-600 px-3.5 py-2 text-xs font-bold text-white hover:bg-amber-700"
          >
            Configurar perfil
          </button>
        </div>
      )}

      {/* Zona de captura / subida */}
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
        <div className="flex flex-col gap-1 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h2 className="text-xl font-bold text-slate-900">Escanear etiqueta de ingredientes</h2>
            <p className="text-sm text-slate-600">
              Fotografía el bloque de <strong>Ingredientes</strong> con buena luz y sin reflejos.
            </p>
          </div>
          {selectedFile && (
            <button
              type="button"
              onClick={handleReset}
              className="inline-flex items-center gap-1.5 self-start rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-semibold text-slate-600 hover:bg-slate-50"
            >
              <RotateCcw className="h-3.5 w-3.5" />
              Nueva foto
            </button>
          )}
        </div>

        {/* Inputs ocultos */}
        <input
          ref={cameraInputRef}
          type="file"
          accept="image/*"
          capture="environment"
          className="hidden"
          onChange={(e) => handleFilePicked(e.target.files?.[0])}
        />
        <input
          ref={fileInputRef}
          type="file"
          accept="image/*"
          className="hidden"
          onChange={(e) => handleFilePicked(e.target.files?.[0])}
        />

        {!previewUrl ? (
          <div className="mt-5 grid grid-cols-1 gap-3 sm:grid-cols-2">
            <button
              type="button"
              onClick={() => cameraInputRef.current?.click()}
              className="flex flex-col items-center justify-center gap-2 rounded-2xl border-2 border-dashed border-indigo-300 bg-indigo-50/50 px-6 py-8 text-center transition hover:border-indigo-500 hover:bg-indigo-50"
            >
              <Camera className="h-9 w-9 text-indigo-600" />
              <span className="text-sm font-bold text-indigo-950">Usar cámara (móvil)</span>
              <span className="text-xs text-indigo-700">Captura directa de la etiqueta</span>
            </button>

            <button
              type="button"
              onClick={() => fileInputRef.current?.click()}
              className="flex flex-col items-center justify-center gap-2 rounded-2xl border-2 border-dashed border-slate-300 bg-slate-50/70 px-6 py-8 text-center transition hover:border-indigo-400 hover:bg-slate-50"
            >
              <Upload className="h-9 w-9 text-slate-600" />
              <span className="text-sm font-bold text-slate-900">Subir fotografía</span>
              <span className="text-xs text-slate-500">JPG, PNG o WEBP (máx. 10 MB)</span>
            </button>
          </div>
        ) : (
          <div className="mt-4 space-y-4">
            <div className="overflow-hidden rounded-2xl border border-slate-200 bg-slate-950">
              <img
                src={previewUrl}
                alt="Vista previa de etiqueta"
                className="mx-auto max-h-72 object-contain"
              />
            </div>

            <div className="flex flex-col gap-3 sm:flex-row">
              <input
                type="text"
                value={productLabel}
                onChange={(e) => setProductLabel(e.target.value)}
                placeholder="Nombre opcional del producto (ej. Galletas de avena marca X)"
                className="flex-1 rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm focus:border-indigo-500 focus:outline-none"
              />
              <button
                type="button"
                onClick={handleAnalyze}
                disabled={loading}
                className="inline-flex items-center justify-center gap-2 rounded-xl bg-indigo-600 px-6 py-2.5 text-sm font-bold text-white shadow-sm transition hover:bg-indigo-700 disabled:opacity-60"
              >
                {loading ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" />
                    Analizando etiqueta...
                  </>
                ) : (
                  <>
                    <Sparkles className="h-4 w-4" />
                    Analizar ingredientes
                  </>
                )}
              </button>
            </div>
          </div>
        )}

        {error && (
          <div className="mt-4 rounded-xl border border-rose-200 bg-rose-50 p-3.5 text-sm text-rose-800">
            {error}
          </div>
        )}
      </div>

      {reportSuccess && (
        <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-3 text-sm font-medium text-emerald-800">
          Gracias: tu reporte de error quedó registrado en el log MLOps para mejora continua.
        </div>
      )}

      {/* Resultados del semáforo y desglose */}
      {result && (
        <div className="space-y-4">
          <TrafficLightCard scan={result} onReportError={(s) => setReportScan(s)} />
          <AllergenBreakdown scan={result} />
        </div>
      )}

      <ReportErrorModal
        scan={reportScan}
        onClose={() => setReportScan(null)}
        onSubmitted={() => setReportSuccess(true)}
      />
    </div>
  );
}
