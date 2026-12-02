import { useEffect, useMemo, useRef, useState } from "react";
import { getTheme } from "../../data/platforms.js";
import { useBalance, usePlatforms, useServices } from "../../hooks/useFive.js";
import PlatformIcon from "../PlatformIcon.jsx";
import CheckoutModal from "./CheckoutModal.jsx";
import { formatBalance } from "./format.js";
import { ServiceCard, ServiceCardSkeleton } from "./ServiceCard.jsx";

const PAGE_SIZE = 12;

/**
 * Fluxo de compra: plataforma -> serviços (API Five) -> serviço -> checkout.
 * Nada aqui é fixo: plataformas, serviços, preços, limites e IDs vêm do backend.
 */
export default function PurchaseSection({ active, onChange }) {
  const { platforms, loading: loadingPlatforms, error: platformsError, reload: reloadPlatforms } = usePlatforms();
  const balance = useBalance();
  const { services, loading, error, reload } = useServices(active);

  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("");
  const [visible, setVisible] = useState(PAGE_SIZE);
  const [selected, setSelected] = useState(null);
  const tabRefs = useRef({});

  // Se a plataforma ativa não estiver habilitada no backend, cai para a primeira disponível.
  useEffect(() => {
    if (platforms.length && !platforms.some((p) => p.key === active)) onChange(platforms[0].key);
  }, [platforms, active, onChange]);

  useEffect(() => {
    setSearch("");
    setCategory("");
    setVisible(PAGE_SIZE);
  }, [active]);

  const platform = platforms.find((p) => p.key === active);
  const theme = getTheme(active);

  const categories = useMemo(() => [...new Set(services.map((s) => s.category).filter(Boolean))].sort(), [services]);

  const filtered = useMemo(() => {
    const term = search.trim().toLowerCase();
    return services.filter(
      (s) =>
        (!category || s.category === category) &&
        (!term || s.name.toLowerCase().includes(term) || s.category.toLowerCase().includes(term) || String(s.service_id) === term)
    );
  }, [services, search, category]);

  function handleTabKeys(e) {
    const i = platforms.findIndex((p) => p.key === active);
    const delta = e.key === "ArrowRight" ? 1 : e.key === "ArrowLeft" ? -1 : 0;
    if (!delta || i < 0) return;
    e.preventDefault();
    const next = platforms[(i + delta + platforms.length) % platforms.length];
    onChange(next.key);
    tabRefs.current[next.key]?.focus();
  }

  return (
    <section id="precos" className="scroll-mt-16 bg-slate-50 py-24">
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <div className="mx-auto mb-10 max-w-2xl text-center">
          <span className="text-xs font-bold uppercase tracking-widest text-indigo-600">Serviços em tempo real</span>
          <h2 className="mt-3 text-3xl font-extrabold tracking-tight text-slate-900 md:text-4xl">Escolha sua rede e o serviço</h2>
        </div>

        {/* Cards de plataforma (filtro por plataforma) */}
        {platformsError ? (
          <ErrorBox message={platformsError} onRetry={reloadPlatforms} />
        ) : (
          <div
            role="tablist"
            aria-label="Plataformas"
            onKeyDown={handleTabKeys}
            className="mb-8 grid grid-cols-2 gap-3 md:grid-cols-4"
          >
            {loadingPlatforms
              ? Array.from({ length: 4 }, (_, i) => <div key={i} className="h-20 animate-pulse rounded-2xl bg-white ring-1 ring-slate-200" />)
              : platforms.map((p) => {
                  const t = getTheme(p.key);
                  const isActive = p.key === active;
                  return (
                    <button
                      key={p.key}
                      ref={(el) => (tabRefs.current[p.key] = el)}
                      role="tab"
                      aria-selected={isActive}
                      aria-controls="painel-servicos"
                      tabIndex={isActive ? 0 : -1}
                      onClick={() => onChange(p.key)}
                      className={`flex items-center gap-3 rounded-2xl p-4 text-left transition ${
                        isActive ? `bg-linear-to-br ${t.gradient} text-white shadow-lg` : "bg-white text-slate-700 ring-1 ring-slate-200 hover:ring-slate-300"
                      }`}
                    >
                      <span
                        className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-xl ${
                          isActive ? "bg-white/15 ring-1 ring-white/30" : `bg-linear-to-br ${t.gradient} text-white`
                        }`}
                      >
                        <PlatformIcon platform={p.key} className="h-6 w-6" />
                      </span>
                      <span className="min-w-0">
                        <span className="block font-bold">{p.name}</span>
                        <span className={`block truncate text-xs ${isActive ? "text-white/80" : "text-slate-500"}`}>{t.tagline}</span>
                      </span>
                    </button>
                  );
                })}
          </div>
        )}

        {/* Barra de busca, categoria e saldo */}
        <div className="mb-6 flex flex-col gap-3 lg:flex-row lg:items-center">
          <div className="relative flex-1">
            <span className="pointer-events-none absolute left-4 top-1/2 -translate-y-1/2 text-slate-400">⌕</span>
            <input
              type="search"
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setVisible(PAGE_SIZE);
              }}
              placeholder={`Buscar serviço ${platform ? `do ${platform.name}` : ""} (nome, categoria ou ID)`}
              aria-label="Buscar serviço"
              className="w-full rounded-xl border border-slate-200 bg-white py-3 pl-10 pr-4 text-sm outline-none focus:border-indigo-400 focus:ring-4 focus:ring-indigo-100"
            />
          </div>
          <select
            value={category}
            onChange={(e) => {
              setCategory(e.target.value);
              setVisible(PAGE_SIZE);
            }}
            aria-label="Filtrar por categoria"
            className="rounded-xl border border-slate-200 bg-white px-4 py-3 text-sm outline-none focus:border-indigo-400 lg:max-w-xs"
          >
            <option value="">Todas as categorias</option>
            {categories.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>
          <BalanceBadge balance={balance} />
        </div>

        {/* Lista de serviços */}
        <div id="painel-servicos" role="tabpanel" aria-busy={loading}>
          {error ? (
            <ErrorBox message={error} onRetry={reload} />
          ) : loading || loadingPlatforms ? (
            <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
              {Array.from({ length: 8 }, (_, i) => (
                <ServiceCardSkeleton key={i} />
              ))}
            </div>
          ) : filtered.length === 0 ? (
            <div className="rounded-3xl bg-white p-12 text-center ring-1 ring-slate-200">
              <p className="font-bold text-slate-900">Nenhum serviço encontrado</p>
              <p className="mt-1 text-sm text-slate-500">
                {services.length ? "Tente outro termo de busca ou categoria." : `Ainda não há serviços disponíveis para ${platform?.name || "esta rede"}.`}
              </p>
            </div>
          ) : (
            <>
              <p className="mb-4 text-sm text-slate-500">
                {filtered.length} {filtered.length === 1 ? "serviço" : "serviços"} disponíveis
              </p>
              <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
                {filtered.slice(0, visible).map((s) => (
                  <ServiceCard key={s.service_id} service={s} theme={theme} onSelect={setSelected} />
                ))}
              </div>
              {visible < filtered.length && (
                <div className="mt-8 text-center">
                  <button
                    type="button"
                    onClick={() => setVisible((v) => v + PAGE_SIZE)}
                    className="rounded-xl bg-white px-6 py-3 text-sm font-bold text-slate-700 ring-1 ring-slate-200 hover:bg-slate-100"
                  >
                    Mostrar mais ({filtered.length - visible})
                  </button>
                </div>
              )}
            </>
          )}
        </div>
      </div>

      {selected && platform && (
        <CheckoutModal service={selected} platform={platform} theme={theme} balance={balance} onClose={() => setSelected(null)} />
      )}
    </section>
  );
}

function BalanceBadge({ balance }) {
  if (!balance.visible && !balance.loading && !balance.error) return null;
  return (
    <div className="flex items-center gap-3 rounded-xl bg-white px-4 py-2.5 ring-1 ring-slate-200">
      <span className={`h-2.5 w-2.5 rounded-full ${balance.error ? "bg-amber-400" : "bg-emerald-500"}`} />
      <div className="text-sm">
        <span className="block text-[11px] uppercase tracking-wider text-slate-500">Saldo disponível</span>
        {balance.loading ? (
          <span className="inline-block h-4 w-20 animate-pulse rounded bg-slate-200" />
        ) : balance.error ? (
          <span className="font-semibold text-amber-600">Indisponível</span>
        ) : (
          <span className="font-bold text-slate-900">{formatBalance(balance.balance, balance.currency)}</span>
        )}
      </div>
      <button
        type="button"
        onClick={() => balance.refresh(true)}
        aria-label="Atualizar saldo"
        className="ml-1 rounded-lg px-2 py-1 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
      >
        ↻
      </button>
    </div>
  );
}

function ErrorBox({ message, onRetry }) {
  return (
    <div role="alert" className="rounded-3xl bg-white p-10 text-center ring-1 ring-rose-200">
      <p className="font-bold text-slate-900">Não foi possível carregar</p>
      <p className="mt-1 text-sm text-slate-500">{message}</p>
      <button type="button" onClick={onRetry} className="mt-5 rounded-xl bg-slate-900 px-5 py-2.5 text-sm font-bold text-white hover:bg-slate-700">
        Tentar novamente
      </button>
    </div>
  );
}
