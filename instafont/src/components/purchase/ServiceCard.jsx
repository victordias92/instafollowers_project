import { useState } from "react";
import { defaultPackage, formatBRL, formatPackage } from "./format.js";

/** Card de loja: nome do serviço, quantidade do pacote, valor final e botão de compra. Nada técnico. */
export function ServiceCard({ service, theme, onSelect }) {
  const [quantity, setQuantity] = useState(() => defaultPackage(service.packages).quantity);
  const pkg = service.packages.find((p) => p.quantity === quantity) || service.packages[0];
  const hasOptions = service.packages.length > 1;

  return (
    <div className="flex flex-col rounded-3xl bg-white p-6 shadow-sm ring-1 ring-slate-200 transition hover:-translate-y-0.5 hover:shadow-xl">
      <h4 className="min-h-[3rem] text-base font-bold leading-snug text-slate-900">{service.display_name}</h4>

      {hasOptions ? (
        <label className="mt-4 block">
          <span className="sr-only">Quantidade</span>
          <select
            value={quantity}
            onChange={(e) => setQuantity(Number(e.target.value))}
            className="w-full cursor-pointer rounded-xl border border-slate-200 bg-slate-50 px-4 py-3 text-sm font-semibold text-slate-800 outline-none focus:border-indigo-400 focus:ring-4 focus:ring-indigo-100"
          >
            {service.packages.map((p) => (
              <option key={p.quantity} value={p.quantity}>
                {formatPackage(p.quantity, service.unit_label)}
              </option>
            ))}
          </select>
        </label>
      ) : (
        <p className="mt-4 rounded-xl bg-slate-50 px-4 py-3 text-sm font-semibold text-slate-800">
          {formatPackage(pkg.quantity, service.unit_label)}
        </p>
      )}

      <p className={`mt-5 text-3xl font-black tracking-tight ${theme.text}`}>{formatBRL(pkg.price)}</p>

      <button
        type="button"
        onClick={() => onSelect(service, pkg)}
        className={`mt-5 w-full rounded-xl py-3.5 text-sm font-bold text-white shadow-md transition hover:opacity-90 ${theme.button}`}
      >
        Comprar
      </button>
    </div>
  );
}

export function ServiceCardSkeleton() {
  return (
    <div className="flex animate-pulse flex-col rounded-3xl bg-white p-6 ring-1 ring-slate-200" aria-hidden="true">
      <div className="h-4 w-full rounded bg-slate-200" />
      <div className="mt-2 h-4 w-2/3 rounded bg-slate-200" />
      <div className="mt-6 h-11 w-full rounded-xl bg-slate-100" />
      <div className="mt-6 h-8 w-28 rounded bg-slate-200" />
      <div className="mt-5 h-12 w-full rounded-xl bg-slate-200" />
    </div>
  );
}
