import { formatBRL, formatNumber } from "./format.js";

export function ServiceCard({ service, theme, onSelect }) {
  return (
    <div className="group flex flex-col rounded-3xl bg-white p-6 shadow-sm ring-1 ring-slate-200 transition hover:-translate-y-0.5 hover:shadow-xl">
      <div className="flex items-start justify-between gap-3">
        <span className={`rounded-full px-2.5 py-1 text-[11px] font-semibold ${theme.soft} ${theme.text}`}>
          {service.category || "Serviço"}
        </span>
        <span className="text-[11px] font-mono text-slate-400">ID {service.service_id}</span>
      </div>

      <h4 className="mt-4 line-clamp-3 text-base font-bold leading-snug text-slate-900" title={service.name}>
        {service.name}
      </h4>

      <div className="mt-4 flex flex-wrap gap-2 text-[11px] font-medium text-slate-500">
        <span className="rounded-lg bg-slate-100 px-2 py-1">
          {formatNumber(service.min)} – {formatNumber(service.max)} un.
        </span>
        {service.refill && <span className="rounded-lg bg-emerald-50 px-2 py-1 text-emerald-700">♻ Reposição</span>}
        {service.cancel && <span className="rounded-lg bg-slate-100 px-2 py-1">Cancelável</span>}
      </div>

      <div className="mt-auto pt-6">
        <div className="flex items-baseline gap-1">
          <span className={`text-2xl font-black ${theme.text}`}>{formatBRL(service.rate)}</span>
          <span className="text-xs text-slate-500">/ 1.000</span>
        </div>
        <button
          type="button"
          onClick={() => onSelect(service)}
          className={`mt-4 w-full rounded-xl py-3 text-sm font-bold text-white shadow-md transition hover:opacity-90 ${theme.button}`}
        >
          Comprar
        </button>
      </div>
    </div>
  );
}

export function ServiceCardSkeleton() {
  return (
    <div className="flex animate-pulse flex-col rounded-3xl bg-white p-6 ring-1 ring-slate-200" aria-hidden="true">
      <div className="h-5 w-24 rounded-full bg-slate-200" />
      <div className="mt-5 h-4 w-full rounded bg-slate-200" />
      <div className="mt-2 h-4 w-2/3 rounded bg-slate-200" />
      <div className="mt-5 h-5 w-28 rounded-lg bg-slate-100" />
      <div className="mt-8 h-7 w-32 rounded bg-slate-200" />
      <div className="mt-4 h-11 w-full rounded-xl bg-slate-200" />
    </div>
  );
}
