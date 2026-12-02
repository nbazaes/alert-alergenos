import React, { useEffect, useRef } from 'react';

/**
 * Refract water/pool caustics canvas.
 * Renders a calm net of sunlit water caustics over aqua shade with faint spectral cusps.
 * Pauses off-screen and collapses to one still frame under prefers-reduced-motion or when paused.
 */
export default function CausticsCanvas({ paused = false, className = '' }) {
  const canvasRef = useRef(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return undefined;

    const ctx = canvas.getContext('2d');
    if (!ctx) return undefined;

    const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const width = 220;
    const height = 140;
    canvas.width = width;
    canvas.height = height;

    let visible = true;
    let rafId = 0;
    let startTime = performance.now();

    const drawFrame = (timeMs) => {
      const t = (timeMs - startTime) * 0.00045; // ~12s full pool cycle
      const img = ctx.createImageData(width, height);
      const data = img.data;

      for (let y = 0; y < height; y += 1) {
        const ny = (y / height) * 4.2;
        for (let x = 0; x < width; x += 1) {
          const nx = (x / width) * 6.4;

          const w1 = Math.sin(nx * 1.4 + t + Math.cos(ny * 1.3 - t * 0.8));
          const w2 = Math.cos(ny * 1.7 - t * 0.9 + Math.sin(nx * 1.1 + t * 0.6));
          const w3 = Math.sin((nx + ny) * 1.05 - t * 1.1);
          const ridge = 1 - Math.min(1, Math.abs(w1 + w2 * 0.8 + w3 * 0.5) * 0.55);
          const cusp = ridge * ridge * ridge;

          // Base aqua shade -> bright sunlit plaster cusp with faint spectral edge
          const idx = (y * width + x) * 4;
          const r = Math.min(255, Math.round(186 + cusp * 69 + (cusp > 0.72 ? (cusp - 0.72) * 32 : 0)));
          const g = Math.min(255, Math.round(224 + cusp * 31));
          const b = Math.min(255, Math.round(234 + cusp * 21));
          data[idx] = r;
          data[idx + 1] = g;
          data[idx + 2] = b;
          data[idx + 3] = 255;
        }
      }
      ctx.putImageData(img, 0, 0);
    };

    drawFrame(startTime);

    if (reducedMotion || paused) {
      return undefined;
    }

    const observer = new IntersectionObserver(
      ([entry]) => {
        visible = entry.isIntersecting;
      },
      { threshold: 0.05 }
    );
    observer.observe(canvas);

    const tick = (now) => {
      if (visible) {
        drawFrame(now);
      }
      rafId = window.requestAnimationFrame(tick);
    };
    rafId = window.requestAnimationFrame(tick);

    return () => {
      observer.disconnect();
      window.cancelAnimationFrame(rafId);
    };
  }, [paused]);

  return (
    <canvas
      ref={canvasRef}
      aria-hidden="true"
      className={`rf-light-mask ${className}`}
    />
  );
}
