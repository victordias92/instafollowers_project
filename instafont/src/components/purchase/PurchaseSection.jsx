import { useEffect, useMemo, useRef, useState } from "react";
import { getTheme } from "../../data/platforms.js";
import { usePlatforms, useServices } from "../../hooks/useFive.js";
import PlatformIcon from "../PlatformIcon.jsx";
import CheckoutModal from "./CheckoutModal.jsx";
import { ServiceCard, ServiceCardSkeleton } from "./ServiceCard.jsx";

const PAGE_SIZE = 12;

/**
 * Loja: plataforma -> tipo de serviço -> card -> checkout.
 * Serviços, nomes, pacotes e valores vêm do backend (API Five). Nada técnico é exibido.
 */
export default function PurchaseSection({ active, onChange }) {
  const { platforms, loading: loadingPlatforms, error: platformsError, reload: reloadPlatforms } = usePlatforms();
  const { services, loading, error, reload } = useServices(active);

  const [search, setSearch] = useState("");
  const [kind, setKind] = useState("");
  const [visible, setVisible] = useState(PAGE_SIZE);
  const [selected, setSelected] = useState(null);
  const tabRefs = useRef({});

  useEffect(() => {
    if (platforms.length && !platforms.some((p) => p.key === active)) onChange(platforms[0].key);
  }, [platforms, active, onChange]);

  useEffect(() => {
    setSearch("");
    setKind("");
    setVisible(PAGE_SIZE);
  }, [active]);

  const platform = platforms.find((p) => p.key === active);
  const theme = getTheme(active);

  // Filtros por tipo (Seguidores, Curtidas...), na ordem que o backend já entrega.
  const kinds = useMemo(() => {
    const seen = new Map();
    services.forEach((s) => !seen.has(s.kind) && seen.set(s.kind, s.kind_label));
    return [...seen].map(([key, label]) => ({ key, label }));
  }, [services]);

  const filtered = useMemo(() => {
    const term = search.trim().toLowerCase();
    return services.filter((s) => (!kind || s.kind === kind) && (!term || s.display_name.toLowerCase().includes(term)));
  }, [services, search, kind]);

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
          <span className="text-xs font-bold uppercase tracking-widest text-indigo-600">Loja</span>
          <h2 className="mt-3 text-3xl font-extrabold tracking-tight text-slate-900 md:text-4xl">Escolha sua rede e o pacote</h2>
          <p className="mt-3 text-slate-600">Pagamento único, entrega rápida e sem pedir senha.</p>
        </div>

        {/* Plataformas */}
        {platformsError ? (
          <ErrorBox message={platformsError} onRetry={reloadPlatforms} />
        ) : (
          <div role="tablist" aria-label="Plataformas" onKeyDown={handleTabKeys} className="mb-8 grid grid-cols-2 gap-3 md:grid-cols-4">
            {loadingPlatforms
              ? Array.from({ length: 4 }, (_, i) => <div key={i} className="h-16 animate-pulse rounded-2xl bg-white ring-1 ring-slate-200" />)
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
                      className={`flex items-center justify-center gap-3 rounded-2xl p-4 font-bold transition ${
                        isActive ? `bg-linear-to-br ${t.gradient} text-white shadow-lg` : "bg-white text-slate-700 ring-1 ring-slate-200 hover:ring-slate-300"
                      }`}
                    >
                      <PlatformIcon platform={p.key} className="h-6 w-6" />
                      {p.name}
                    </button>
                  );
                })}
          </div>
        )}

        {/* Tipo de serviço + busca */}
        <div className="mb-8 flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
          <div className="flex gap-2 overflow-x-auto pb-1" role="group" aria-label="Tipo de serviço">
            {[{ key: "", label: "Todos" }, ...kinds].map((k) => (
              <button
                key={k.key || "all"}
                type="button"
                aria-pressed={kind === k.key}
                onClick={() => {
                  setKind(k.key);
                  setVisible(PAGE_SIZE);
                }}
                className={`whitespace-nowrap rounded-full px-4 py-2 text-sm font-semibold transition ${
                  kind === k.key ? "bg-slate-900 text-white" : "bg-white text-slate-600 ring-1 ring-slate-200 hover:bg-slate-100"
                }`}
              >
                {k.label}
              </button>
            ))}
          </div>
          <input
            type="search"
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              setVisible(PAGE_SIZE);
            }}
            placeholder="Buscar serviço"
            aria-label="Buscar serviço"
            className="w-full rounded-xl border border-slate-200 bg-white px-4 py-3 text-sm outline-none focus:border-indigo-400 focus:ring-4 focus:ring-indigo-100 lg:max-w-xs"
          />
        </div>

        {/* Cards */}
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
                {services.length ? "Tente outra busca." : `Em breve teremos serviços para ${platform?.name || "esta rede"}.`}
              </p>
            </div>
          ) : (
            <>
              <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
                {filtered.slice(0, visible).map((s) => (
                  <ServiceCard key={s.service_id} service={s} theme={theme} onSelect={(service, pkg) => setSelected({ service, pkg })} />
                ))}
              </div>
              {visible < filtered.length && (
                <div className="mt-8 text-center">
                  <button
                    type="button"
                    onClick={() => setVisible((v) => v + PAGE_SIZE)}
                    className="rounded-xl bg-white px-6 py-3 text-sm font-bold text-slate-700 ring-1 ring-slate-200 hover:bg-slate-100"
                  >
                    Ver mais serviços
                  </button>
                </div>
              )}
            </>
          )}
        </div>
      </div>

      {selected && platform && (
        <CheckoutModal service={selected.service} pkg={selected.pkg} platform={platform} theme={theme} onClose={() => setSelected(null)} />
      )}
    </section>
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
