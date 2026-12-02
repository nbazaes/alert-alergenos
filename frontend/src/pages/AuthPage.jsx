import React, { useState } from 'react';
import { Lock, ShieldCheck, User } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import CausticsCanvas from '../components/CausticsCanvas';

export default function AuthPage() {
  const { login, register } = useAuth();
  const [mode, setMode] = useState('login');
  const [alias, setAlias] = useState('');
  const [password, setPassword] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      if (mode === 'login') {
        await login(alias, password);
      } else {
        await register(alias, password);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-dvh bg-paper px-4 py-10 text-ink sm:py-16">
      <div className="rf-shell">
        <div className="rf-stage grid grid-cols-1 items-center gap-8 p-6 sm:p-10 lg:grid-cols-12">
          <CausticsCanvas paused />

          {/* Columna de identidad sobre yeso limpio */}
          <div className="relative z-10 space-y-5 lg:col-span-6">
            <div className="flex items-center gap-2.5 text-accent">
              <ShieldCheck className="h-6 w-6 shrink-0" aria-hidden="true" />
              <span className="font-display text-lg text-ink">AllerScan AI</span>
            </div>

            <h1 className="font-display text-3xl font-normal text-ink sm:text-4xl">
              Escáner de ingredientes y alérgenos ocultos
            </h1>

            <p className="max-w-[46ch] text-base leading-relaxed text-ink-2">
              Analiza fotografías de etiquetas frente a los 14 alérgenos obligatorios del MINSAL y
              recibe un semáforo de seguridad auditable en menos de 10 segundos.
            </p>

            <div className="border-t border-rule pt-4 text-sm leading-relaxed text-muted">
              <strong className="font-medium text-ink">Privacidad por diseño:</strong> cuentas
              seudonimizadas sin RUT, correo ni nombre real; contraseña cifrada con{' '}
              <code>bcrypt</code>.
            </div>
          </div>

          {/* Panel claro flotando sobre la luz refractada */}
          <div className="rf-surface-lead relative z-10 p-6 sm:p-8 lg:col-span-6">
            <div
              role="tablist"
              aria-label="Modo de acceso"
              className="grid grid-cols-2 gap-1 rounded-pill bg-paper-2 p-1"
            >
              <button
                type="button"
                role="tab"
                aria-selected={mode === 'login'}
                onClick={() => {
                  setMode('login');
                  setError('');
                }}
                className={`min-h-[40px] rounded-pill px-4 text-sm font-medium whitespace-nowrap transition-colors ${
                  mode === 'login' ? 'bg-light text-ink shadow-card' : 'text-muted hover:text-ink'
                }`}
              >
                Iniciar sesión
              </button>
              <button
                type="button"
                role="tab"
                aria-selected={mode === 'register'}
                onClick={() => {
                  setMode('register');
                  setError('');
                }}
                className={`min-h-[40px] rounded-pill px-4 text-sm font-medium whitespace-nowrap transition-colors ${
                  mode === 'register' ? 'bg-light text-ink shadow-card' : 'text-muted hover:text-ink'
                }`}
              >
                Crear alias
              </button>
            </div>

            <form onSubmit={handleSubmit} className="mt-6 space-y-4">
              <div>
                <label htmlFor="auth-alias" className="block text-sm font-medium text-ink">
                  Alias seudónimo
                </label>
                <div className="relative mt-1.5">
                  <User
                    className="pointer-events-none absolute left-3.5 top-3 h-4 w-4 text-muted"
                    aria-hidden="true"
                  />
                  <input
                    id="auth-alias"
                    name="alias"
                    type="text"
                    autoComplete="username"
                    required
                    minLength={3}
                    maxLength={40}
                    value={alias}
                    onChange={(e) => setAlias(e.target.value)}
                    placeholder="ej. familia_celiaca01"
                    className="rf-input pl-10"
                  />
                </div>
                <p className="mt-1 min-h-[1lh] text-xs text-muted">
                  Solo letras, números, punto, guion o guion bajo (sin espacios).
                </p>
              </div>

              <div>
                <label htmlFor="auth-password" className="block text-sm font-medium text-ink">
                  Contraseña
                </label>
                <div className="relative mt-1.5">
                  <Lock
                    className="pointer-events-none absolute left-3.5 top-3 h-4 w-4 text-muted"
                    aria-hidden="true"
                  />
                  <input
                    id="auth-password"
                    name="password"
                    type="password"
                    autoComplete={mode === 'login' ? 'current-password' : 'new-password'}
                    required
                    minLength={6}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Mínimo 6 caracteres"
                    className="rf-input pl-10"
                  />
                </div>
              </div>

              {error && (
                <div
                  role="alert"
                  className="rounded-inner border border-danger-border bg-danger-soft px-3.5 py-2.5 text-sm text-danger"
                >
                  {error}
                </div>
              )}

              <button
                type="submit"
                disabled={loading}
                aria-busy={loading}
                className="rf-btn w-full"
              >
                {loading
                  ? 'Procesando…'
                  : mode === 'login'
                  ? 'Entrar a AllerScan AI'
                  : 'Crear cuenta seudonimizada'}
              </button>
            </form>
          </div>
        </div>
      </div>
    </div>
  );
}
