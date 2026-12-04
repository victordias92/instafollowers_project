import { useEffect, useMemo, useRef, useState } from "react";
import { getTheme } from "../../data/platforms.js";
import { usePlatforms, useServices } from "../../hooks/useFive.js";
import PlatformIcon from "../PlatformIcon.jsx";
import CheckoutModal from "./CheckoutModal.jsx";
import { ServiceCard, ServiceCardSkeleton } from "./ServiceCard.jsx";

/**
 * Vitrine ranqueada: para cada tipo de serviço (Seguidores, Curtidas...) o backend devolve
 * os 4 melhores, já ordenados do melhor ao pior, com nota, plano e preço em R$.
 * Plataformas com `available: false` aparecem como "Em breve".
 */
export default function PurchaseSection({ active, onChange }) {
  const { platforms, loading: loadingPlatforms, error: platformsError, reload: reloadPlatforms } = usePlatforms();
  const platform = platforms.find((p) => p.key === active);
  const available = platform?.available !== false;
  const { services, loading, error, reload } = useServices(active, !!platform && available);

  const [search, setSearch] = useState("");
  const [kind, setKind] = useState("");
  const [selected, setSelected] = useState(null);
  const tabRefs = useRef({});

  useEffect(() => {
    if (platforms.length && !platforms.some((p) => p.key === active)) onChange(platforms[0].key);
  }, [platforms, active, onChange]);

  useEffect(() => {
    setSearch("");
    setKind("");
  }, [active]);

  const theme = getTheme(active);

  // Agrupa por tipo mantendo a ordem (e o ranking) que o backend entrega.
  const groups = useMemo(() => {
    const term = search.trim().toLowerCase();
    const map = new Map();
    services.forEach((s) => {
      if (!map.has(s.kind)) map.set(s.kind, { key: s.kind, label: s.kind_label, items: [] });
      if (!term || s.display_name.toLowerCase().includes(term)) map.get(s.kind).items.push(s);
    });
    return [...map.values()];
  }, [services, search]);

  const visibleGroups = groups.filter((g) => (!kind || g.key === kind) && g.items.length);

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
          <h2 className="mt-3 text-3xl font-extrabold tracking-tight text-slate-900 md:text-4xl">Os melhores serviços, já classificados</h2>
          <p className="mt-3 text-slate-600">Para cada tipo de serviço mostramos as 4 melhores opções, da maior para a menor qualidade.</p>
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
                      className={`relative flex items-center justify-center gap-3 rounded-2xl p-4 font-bold transition ${
                        isActive ? `bg-linear-to-br ${t.gradient} text-white shadow-lg` : "bg-white text-slate-700 ring-1 ring-slate-200 hover:ring-slate-300"
                      } ${p.available ? "" : "opacity-60"}`}
                    >
                      <PlatformIcon platform={p.key} className="h-6 w-6" />
                      {p.name}
                      {!p.available && (
                        <span className="absolute -top-2 right-2 rounded-full bg-amber-400 px-2 py-0.5 text-[10px] font-black uppercase text-slate-900">
                          Em breve
                        </span>
                      )}
                    </button>
                  );
                })}
          </div>
        )}

        {platform && !available ? (
          <ComingSoon name={platform.name} theme={theme} platformKey={platform.key} />
        ) : (
          <>
            {/* Tipo de serviço + busca */}
            <div className="mb-8 flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
              <div className="flex gap-2 overflow-x-auto pb-1" role="group" aria-label="Tipo de serviço">
                {[{ key: "", label: "Todos" }, ...groups.map((g) => ({ key: g.key, label: g.label }))].map((k) => (
                  <button
                    key={k.key || "all"}
                    type="button"
                    aria-pressed={kind === k.key}
                    onClick={() => setKind(k.key)}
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
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Buscar serviço"
                aria-label="Buscar serviço"
                className="w-full rounded-xl border border-slate-200 bg-white px-4 py-3 text-sm outline-none focus:border-indigo-400 focus:ring-4 focus:ring-indigo-100 lg:max-w-xs"
              />
            </div>

            <div id="painel-servicos" role="tabpanel" aria-busy={loading}>
              {error ? (
                <ErrorBox message={error} onRetry={reload} />
              ) : loading || loadingPlatforms ? (
                <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-4">
                  {Array.from({ length: 4 }, (_, i) => (
                    <ServiceCardSkeleton key={i} />
                  ))}
                </div>
              ) : visibleGroups.length === 0 ? (
                <div className="rounded-3xl bg-white p-12 text-center ring-1 ring-slate-200">
                  <p className="font-bold text-slate-900">Nenhum serviço encontrado</p>
                  <p className="mt-1 text-sm text-slate-500">
                    {services.length ? "Tente outra busca." : `Em breve teremos serviços para ${platform?.name || "esta rede"}.`}
                  </p>
                </div>
              ) : (
                <div className="space-y-14">
                  {visibleGroups.map((g) => (
                    <div key={g.key}>
                      <h3 className="mb-5 text-xl font-black text-slate-900">
                        {g.label} para {platform?.name}
                      </h3>
                      <div className="grid items-stretch gap-5 sm:grid-cols-2 xl:grid-cols-4">
                        {g.items.map((s) => (
                          <ServiceCard key={s.service_id} service={s} theme={theme} onSelect={(service, pkg) => setSelected({ service, pkg })} />
                        ))}
                      </div>
                    </div>
                  ))}
                  <p className="text-center text-xs text-slate-400">
                    Nota e estrelas: classificação da InstaBoost (0 a 100) com base em qualidade, velocidade, estabilidade,
                    recursos, suporte, segurança, histórico de entregas e custo-benefício. Não são avaliações de clientes.
                  </p>
                </div>
              )}
            </div>
          </>
        )}
      </div>

      {selected && platform && (
        <CheckoutModal service={selected.service} pkg={selected.pkg} platform={platform} theme={theme} onClose={() => setSelected(null)} />
      )}
    </section>
  );
}

function ComingSoon({ name, theme, platformKey }) {
  return (
    <div className={`relative overflow-hidden rounded-[2rem] bg-linear-to-br ${theme.gradient} p-12 text-center text-white`}>
      <span className="mx-auto flex h-16 w-16 items-center justify-center rounded-2xl bg-white/15 ring-1 ring-white/30">
        <PlatformIcon platform={platformKey} className="h-9 w-9" />
      </span>
      <h3 className="mt-5 text-3xl font-black">{name}: em breve</h3>
      <p className="mx-auto mt-2 max-w-md text-white/85">Estamos preparando os serviços para {name}. Enquanto isso, confira Instagram e TikTok.</p>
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
