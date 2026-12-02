import { useRef } from "react";
import { PLATFORMS, PLATFORM_BY_KEY } from "../data/platforms.js";
import PlatformIcon from "./PlatformIcon.jsx";

export default function PlatformTabs({ active, onChange, onBuy }) {
  const platform = PLATFORM_BY_KEY[active];
  const tabRefs = useRef({});

  // Navegação por teclado entre abas (setas esquerda/direita)
  function handleKeyDown(e) {
    const index = PLATFORMS.findIndex((p) => p.key === active);
    let next = null;
    if (e.key === "ArrowRight") next = PLATFORMS[(index + 1) % PLATFORMS.length];
    if (e.key === "ArrowLeft") next = PLATFORMS[(index - 1 + PLATFORMS.length) % PLATFORMS.length];
    if (next) {
      e.preventDefault();
      onChange(next.key);
      tabRefs.current[next.key]?.focus();
    }
  }

  return (
    <section id="precos" className="py-24 bg-slate-50 scroll-mt-16">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="text-center max-w-2xl mx-auto mb-10">
          <span className="text-xs font-bold uppercase tracking-widest text-indigo-600">Planos por plataforma</span>
          <h2 className="mt-3 text-3xl md:text-4xl font-extrabold text-slate-900 tracking-tight">
            Escolha sua rede e comece a crescer
          </h2>
        </div>

        {/* Abas */}
        <div
          role="tablist"
          aria-label="Plataformas"
          onKeyDown={handleKeyDown}
          className="mx-auto mb-10 flex w-full max-w-2xl gap-1 overflow-x-auto rounded-2xl bg-white p-1.5 shadow-sm ring-1 ring-slate-200"
        >
          {PLATFORMS.map((p) => {
            const selected = p.key === active;
            return (
              <button
                key={p.key}
                ref={(el) => (tabRefs.current[p.key] = el)}
                role="tab"
                id={`tab-${p.key}`}
                aria-selected={selected}
                aria-controls={`panel-${p.key}`}
                tabIndex={selected ? 0 : -1}
                onClick={() => onChange(p.key)}
                className={`flex flex-1 items-center justify-center gap-2 whitespace-nowrap rounded-xl px-4 py-3 text-sm font-bold transition ${
                  selected
                    ? `bg-linear-to-r ${p.theme.gradient} text-white shadow-md`
                    : "text-slate-500 hover:bg-slate-100 hover:text-slate-800"
                }`}
              >
                <PlatformIcon platform={p.key} className="w-5 h-5" />
                {p.name}
              </button>
            );
          })}
        </div>

        {/* Painel */}
        <div
          role="tabpanel"
          id={`panel-${platform.key}`}
          aria-labelledby={`tab-${platform.key}`}
          className={`relative overflow-hidden rounded-[2rem] bg-linear-to-br ${platform.theme.gradient} p-6 sm:p-10 md:p-14`}
        >
          <div className="pointer-events-none absolute -right-24 -top-24 h-72 w-72 rounded-full bg-white/10 blur-2xl" />
          <div className="pointer-events-none absolute -bottom-32 -left-20 h-80 w-80 rounded-full bg-black/10 blur-3xl" />

          <div className="relative flex flex-col md:flex-row md:items-end md:justify-between gap-6 mb-10">
            <div className="flex items-center gap-4">
              <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-white/15 text-white ring-1 ring-white/30 backdrop-blur">
                <PlatformIcon platform={platform.key} className="w-9 h-9" />
              </div>
              <div>
                <h3 className="text-3xl font-black text-white">Pacotes para {platform.name}</h3>
                <p className="mt-1 text-white/80">{platform.tagline}</p>
              </div>
            </div>
            <div className="flex flex-wrap gap-2">
              {platform.services.map((s) => (
                <span key={s} className="rounded-full bg-white/15 px-3 py-1 text-xs font-semibold text-white ring-1 ring-white/25">
                  {s}
                </span>
              ))}
            </div>
          </div>

          <div className="relative grid gap-6 lg:grid-cols-3">
            {platform.plans.map((plan) => (
              <PlanCard key={plan.id} plan={plan} platform={platform} onBuy={onBuy} />
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}

function PlanCard({ plan, platform, onBuy }) {
  const { theme } = platform;

  return (
    <div
      className={`relative flex flex-col rounded-3xl bg-white p-8 shadow-xl transition hover:-translate-y-1 ${
        plan.highlight ? `ring-4 ${theme.ring}` : ""
      }`}
    >
      {plan.highlight && (
        <span className={`absolute -top-3 left-8 rounded-full px-3 py-1 text-xs font-bold text-white ${theme.button}`}>
          Mais vendido
        </span>
      )}

      <div className="flex items-center justify-between">
        <h4 className="text-lg font-bold text-slate-900">{plan.title}</h4>
        <span className={`flex h-10 w-10 items-center justify-center rounded-xl ${theme.soft} ${theme.text}`}>
          <PlatformIcon platform={platform.key} className="w-5 h-5" />
        </span>
      </div>

      <div className="mt-6">
        <span className="text-5xl font-black tracking-tight text-slate-900">{plan.amount}</span>
        <span className="ml-2 text-sm font-medium text-slate-500">{plan.unit}</span>
      </div>

      <div className={`mt-4 text-2xl font-extrabold ${theme.text}`}>
        {plan.available ? `R$ ${plan.price}` : "Em breve"}
      </div>

      <ul className="mt-6 space-y-3 text-sm text-slate-600 flex-1">
        {plan.features.map((f) => (
          <li key={f} className="flex items-start gap-2">
            <span className={`mt-0.5 font-bold ${theme.text}`}>✓</span>
            {f}
          </li>
        ))}
      </ul>

      <button
        type="button"
        disabled={!plan.available}
        onClick={() => onBuy(plan, platform)}
        className={`mt-8 w-full rounded-xl py-3.5 text-sm font-bold text-white shadow-md transition hover:opacity-90 disabled:cursor-not-allowed disabled:bg-none disabled:bg-slate-300 disabled:shadow-none ${theme.button}`}
      >
        {plan.available ? "Comprar agora" : "Disponível em breve"}
      </button>
    </div>
  );
}
