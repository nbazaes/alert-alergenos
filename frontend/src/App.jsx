import React, { useState } from 'react';
import { BarChart3, Camera, History, LogOut, ShieldCheck, SlidersHorizontal } from 'lucide-react';
import { useAuth } from './context/AuthContext';
import AuthPage from './pages/AuthPage';
import ScannerPage from './pages/ScannerPage';
import ProfilePage from './pages/ProfilePage';
import HistoryPage from './pages/HistoryPage';
import MetricsPage from './pages/MetricsPage';

const TABS = [
  { id: 'scanner', label: 'Escáner', icon: Camera },
  { id: 'profile', label: 'Mi perfil', icon: SlidersHorizontal },
  { id: 'history', label: 'Historial', icon: History },
  { id: 'metrics', label: 'Métricas', icon: BarChart3 },
];

export default function App() {
  const { user, profile, logout } = useAuth();
  const [activeTab, setActiveTab] = useState('scanner');

  if (!user) {
    return <AuthPage />;
  }

  return (
    <div className="min-h-dvh bg-paper pb-24 text-ink sm:pb-12">
      <a className="rf-skip" href="#main">
        Ir al contenido
      </a>

      {/* Barra superior opaca */}
      <header className="rf-bar sticky top-0 border-b border-rule">
        <div className="rf-shell flex h-16 items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <ShieldCheck className="h-5 w-5 shrink-0 text-accent" aria-hidden="true" />
            <span className="font-display text-lg font-normal tracking-tight text-ink">
              AllerScan AI
            </span>
          </div>

          <nav aria-label="Secciones principales" className="hidden items-center gap-1 sm:flex">
            {TABS.map((tab) => {
              const Icon = tab.icon;
              const active = activeTab === tab.id;
              return (
                <button
                  key={tab.id}
                  type="button"
                  aria-current={active ? 'page' : undefined}
                  onClick={() => setActiveTab(tab.id)}
                  className="rf-tab"
                >
                  <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
                  {tab.label}
                </button>
              );
            })}
          </nav>

          <div className="flex items-center gap-3">
            <div className="hidden text-right sm:block">
              <div className="text-sm font-medium text-ink">@{user.alias}</div>
              <div className="num text-xs text-muted">
                {profile?.restrictions?.length || 0} restricción(es)
              </div>
            </div>
            <button
              type="button"
              onClick={logout}
              aria-label="Cerrar sesión"
              title="Cerrar sesión"
              className="rf-btn-quiet px-3"
            >
              <LogOut className="h-4 w-4" aria-hidden="true" />
            </button>
          </div>
        </div>
      </header>

      <main id="main" className="rf-shell py-8">
        {activeTab === 'scanner' && (
          <ScannerPage onNavigateProfile={() => setActiveTab('profile')} />
        )}
        {activeTab === 'profile' && <ProfilePage />}
        {activeTab === 'history' && <HistoryPage />}
        {activeTab === 'metrics' && <MetricsPage />}
      </main>

      {/* Navegación inferior móvil opaca */}
      <nav
        aria-label="Navegación móvil"
        className="rf-bar fixed bottom-0 left-0 right-0 grid grid-cols-4 border-t border-rule sm:hidden"
      >
        {TABS.map((tab) => {
          const Icon = tab.icon;
          const active = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              type="button"
              aria-current={active ? 'page' : undefined}
              onClick={() => setActiveTab(tab.id)}
              className={`flex min-h-[56px] flex-col items-center justify-center gap-1 text-xs font-medium whitespace-nowrap transition-colors ${
                active ? 'text-accent-hi' : 'text-muted'
              }`}
            >
              <Icon className="h-5 w-5" aria-hidden="true" />
              {tab.label}
            </button>
          );
        })}
      </nav>
    </div>
  );
}
