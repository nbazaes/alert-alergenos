import React, { useEffect, useRef, useState } from 'react';
import { Camera, Loader2, RotateCcw, Sparkles, Upload } from 'lucide-react';
import { api } from '../api/client';
import { useAuth } from '../context/AuthContext';
import CausticsCanvas from '../components/CausticsCanvas';
import TrafficLightCard from '../components/TrafficLightCard';
import AllergenBreakdown from '../components/AllergenBreakdown';
import AnalysisModal from '../components/AnalysisModal';
import ReportErrorModal from '../components/ReportErrorModal';

export default function ScannerPage({ onNavigateProfile }) {
  const { profile } = useAuth();
  const fileInputRef = useRef(null);
  const cameraInputRef = useRef(null);
  const resultRef = useRef(null);

  const [selectedFile, setSelectedFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState('');
  const [productLabel, setProductLabel] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState(null);
  const [reportScan, setReportScan] = useState(null);
  const [reportSuccess, setReportSuccess] = useState(false);

  useEffect(() => {
    if (!result || loading) return;
    const node = resultRef.current;
    if (!node) return;
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    node.scrollIntoView({ behavior: reduced ? 'auto' : 'smooth', block: 'start' });
    node.focus({ preventScroll: true });
  }, [result, loading]);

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
    <div className="space-y-8">
      {restrictionsCount === 0 && (
        <div className="flex flex-col items-start justify-between gap-3 rounded-card border border-caution-border bg-caution-soft px-5 py-4 sm:flex-row sm:items-center">
          <p className="text-sm text-ink">
            <strong className="font-medium">Aún no configuras tus alergias.</strong> Selecciona tus
            restricciones MINSAL para recibir un semáforo personalizado.
          </p>
          <button
            type="button"
            onClick={onNavigateProfile}
            className="rf-btn-quiet shrink-0"
          >
            Configurar perfil
          </button>
        </div>
      )}

      {/* Escenario Refract: yeso a la izquierda, luz cáustica fija y superficie clara a la derecha */}
      <section className="rf-stage p-6 sm:p-8">
        <CausticsCanvas paused />

        <div className="relative z-10 flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
          <div>
            <h1 className="font-display text-2xl font-normal text-ink sm:text-3xl">
              Escanear etiqueta de ingredientes
            </h1>
            <p className="mt-1.5 text-base text-ink-2">
              Fotografía el bloque de ingredientes con buena luz y sin reflejos.
            </p>
          </div>
          {selectedFile && (
            <button type="button" onClick={handleReset} className="rf-btn-quiet self-start text-xs">
              <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
              Nueva foto
            </button>
          )}
        </div>

        {/* Inputs de archivo y cámara móvil */}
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

        <div className="rf-surface-lead relative z-10 mt-6 p-5 sm:p-6">
          {!previewUrl ? (
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div className="flex flex-col justify-between gap-4 rounded-inner bg-paper-2 p-5">
                <div className="flex items-start gap-3">
                  <Camera className="mt-0.5 h-5 w-5 shrink-0 text-accent" aria-hidden="true" />
                  <div>
                    <h2 className="font-display text-lg font-normal text-ink">Cámara móvil</h2>
                    <p className="mt-1 text-sm text-muted">
                      Captura directa de la lista de ingredientes trasera.
                    </p>
                  </div>
                </div>
                <button
                  type="button"
                  onClick={() => cameraInputRef.current?.click()}
                  className="rf-btn w-full"
                >
                  <Camera className="h-4 w-4" aria-hidden="true" />
                  Usar cámara
                </button>
              </div>

              <div className="flex flex-col justify-between gap-4 rounded-inner bg-paper-2 p-5">
                <div className="flex items-start gap-3">
                  <Upload className="mt-0.5 h-5 w-5 shrink-0 text-ink-2" aria-hidden="true" />
                  <div>
                    <h2 className="font-display text-lg font-normal text-ink">Subir fotografía</h2>
                    <p className="mt-1 text-sm text-muted">
                      JPG, PNG o WEBP hasta 10&nbsp;MB desde tu dispositivo.
                    </p>
                  </div>
                </div>
                <button
                  type="button"
                  onClick={() => fileInputRef.current?.click()}
                  className="rf-btn-quiet w-full"
                >
                  <Upload className="h-4 w-4" aria-hidden="true" />
                  Elegir archivo
                </button>
              </div>
            </div>
          ) : (
            <div className="space-y-4">
              <div className="overflow-hidden rounded-inner bg-paper-3">
                <img
                  src={previewUrl}
                  alt="Vista previa de la etiqueta cargada"
                  className="mx-auto max-h-72 object-contain"
                />
              </div>

              <div className="flex flex-col gap-3 sm:flex-row">
                <label htmlFor="product-label-input" className="visually-hidden">
                  Nombre opcional del producto
                </label>
                <input
                  id="product-label-input"
                  name="product_label"
                  type="text"
                  value={productLabel}
                  onChange={(e) => setProductLabel(e.target.value)}
                  placeholder="Nombre opcional del producto (ej. Galletas de avena)"
                  className="rf-input flex-1"
                />
                <button
                  type="button"
                  onClick={handleAnalyze}
                  disabled={loading}
                  aria-busy={loading}
                  className="rf-btn shrink-0 whitespace-nowrap"
                >
                  {loading ? (
                    <>
                      <Loader2 className="rf-spin h-4 w-4" aria-hidden="true" />
                      Analizando…
                    </>
                  ) : (
                    <>
                      <Sparkles className="h-4 w-4" aria-hidden="true" />
                      Analizar ingredientes
                    </>
                  )}
                </button>
              </div>
            </div>
          )}

          {error && (
            <div
              role="alert"
              className="mt-4 rounded-inner border border-danger-border bg-danger-soft px-4 py-3 text-sm text-danger"
            >
              {error}
            </div>
          )}
        </div>
      </section>

      {reportSuccess && (
        <div
          role="status"
          className="rounded-inner border border-safe-border bg-safe-soft px-4 py-3 text-sm text-safe"
        >
          Tu reporte de error quedó registrado en el log MLOps para mejora continua.
        </div>
      )}

      {result && (
        <div
          ref={resultRef}
          tabIndex={-1}
          aria-label="Resultado del análisis"
          className="space-y-6 scroll-mt-20 focus:outline-none"
        >
          <TrafficLightCard scan={result} onReportError={(s) => setReportScan(s)} />
          <AllergenBreakdown scan={result} />
        </div>
      )}

      <AnalysisModal open={loading} productLabel={productLabel} />

      <ReportErrorModal
        scan={reportScan}
        onClose={() => setReportScan(null)}
        onSubmitted={() => setReportSuccess(true)}
      />
    </div>
  );
}
