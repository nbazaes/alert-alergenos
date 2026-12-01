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
  { id: 'profile', label: 'Mi Perfil', icon: SlidersHorizontal },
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
    <div className="min-h-screen bg-slate-50 pb-20 sm:pb-10">
      {/* Header */}
      <header className="sticky top-0 z-30 border-b border-slate-200 bg-white/95 backdrop-blur">
        <div className="mx-auto flex max-w-4xl items-center justify-between px-4 py-3">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-600 text-white shadow-sm">
              <ShieldCheck className="h-5 w-5" />
            </div>
            <div>
              <span className="text-base font-extrabold tracking-tight text-slate-900">
                AllerScan AI
              </span>
              <span className="ml-2 hidden rounded-full bg-indigo-50 px-2 py-0.5 text-[11px] font-semibold text-indigo-700 sm:inline">
                MINSAL 14 Alérgenos
              </span>
            </div>
          </div>

          {/* Nav escritorio */}
          <nav className="hidden items-center gap-1 sm:flex">
            {TABS.map((tab) => {
              const Icon = tab.icon;
              const active = activeTab === tab.id;
              return (
                <button
                  key={tab.id}
                  type="button"
                  onClick={() => setActiveTab(tab.id)}
                  className={`inline-flex items-center gap-1.5 rounded-xl px-3 py-2 text-xs font-bold transition ${
                    active
                      ? 'bg-indigo-600 text-white shadow-sm'
                      : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900'
                  }`}
                >
                  <Icon className="h-4 w-4" />
                  {tab.label}
                </button>
              );
            })}
          </nav>

          <div className="flex items-center gap-2">
            <div className="hidden text-right sm:block">
              <div className="text-xs font-bold text-slate-800">@{user.alias}</div>
              <div className="text-[11px] text-slate-400">
                {profile?.restrictions?.length || 0} restricción(es)
              </div>
            </div>
            <button
              type="button"
              onClick={logout}
              title="Cerrar sesión"
              className="rounded-xl border border-slate-200 p-2 text-slate-500 transition hover:bg-slate-100 hover:text-slate-900"
            >
              <LogOut className="h-4 w-4" />
            </button>
          </div>
        </div>
      </header>

      {/* Contenido principal */}
      <main className="mx-auto max-w-4xl px-4 py-6">
        {activeTab === 'scanner' && (
          <ScannerPage onNavigateProfile={() => setActiveTab('profile')} />
        )}
        {activeTab === 'profile' && <ProfilePage />}
        {activeTab === 'history' && <HistoryPage />}
        {activeTab === 'metrics' && <MetricsPage />}
      </main>

      {/* Navegación inferior móvil */}
      <nav className="fixed bottom-0 left-0 right-0 z-30 grid grid-cols-4 border-t border-slate-200 bg-white sm:hidden">
        {TABS.map((tab) => {
          const Icon = tab.icon;
          const active = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              type="button"
              onClick={() => setActiveTab(tab.id)}
              className={`flex flex-col items-center justify-center gap-1 py-2.5 text-[11px] font-bold ${
                active ? 'text-indigo-600' : 'text-slate-500'
              }`}
            >
              <Icon className="h-5 w-5" />
              {tab.label}
            </button>
          );
        })}
      </nav>
    </div>
  );
}
