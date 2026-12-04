import { useState } from "react";
import { defaultPackage, formatBRL, formatPackage } from "./format.js";

const RANK_LABEL = {
  1: { icon: "🏆", text: "1º Lugar" },
  2: { icon: "🥈", text: "2º Lugar" },
  3: { icon: "🥉", text: "3º Lugar" },
  4: { icon: "4️⃣", text: "4º Lugar" },
};

/**
 * Card da vitrine ranqueada: posição, nota, plano, selos, vantagens, pacote, preço e compra.
 * A nota é a classificação interna da InstaBoost (não é avaliação de clientes).
 */
export function ServiceCard({ service, theme, onSelect }) {
  const [quantity, setQuantity] = useState(() => defaultPackage(service.packages).quantity);
  const pkg = service.packages.find((p) => p.quantity === quantity) || service.packages[0];
  const top = service.rank === 1;
  const premium = service.plan.key === "premium_elite";
  const rank = RANK_LABEL[service.rank] || { icon: "", text: `${service.rank}º Lugar` };

  return (
    <div
      className={`relative flex flex-col rounded-3xl bg-white p-6 transition hover:-translate-y-0.5 hover:shadow-xl ${
        top ? `shadow-xl ring-4 ${theme.ring}` : "shadow-sm ring-1 ring-slate-200"
      }`}
    >
      {top && (
        <div className={`-mx-6 -mt-6 mb-5 rounded-t-3xl px-4 py-2 text-center text-[11px] font-black tracking-wide text-white ${theme.button}`}>
          👑 RECOMENDADO · 🏆 MELHOR QUALIDADE{premium && " · 💎 PLANO PREMIUM"}
        </div>
      )}

      <div className="flex items-center justify-between gap-2">
        <span className="text-sm font-black text-slate-900">
          {rank.icon} {rank.text}
        </span>
        <span className={`rounded-full px-2.5 py-1 text-xs font-bold ${theme.soft} ${theme.text}`}>
          Nota {service.score}/100
        </span>
      </div>

      <h4 className="mt-3 min-h-[2.75rem] text-base font-bold leading-snug text-slate-900">{service.display_name}</h4>

      <div className="mt-2 flex items-center justify-between gap-2 text-sm">
        <span className="font-semibold text-slate-700">
          {service.plan.emoji} Plano {service.plan.label}
        </span>
        <span aria-label={`${service.plan.stars} de 5 estrelas`} title="Classificação InstaBoost">
          {service.plan.badges}
          <span className="text-amber-400">{"★".repeat(service.plan.stars)}</span>
          <span className="text-slate-200">{"★".repeat(5 - service.plan.stars)}</span>
        </span>
      </div>

      <ul className="mt-4 space-y-1.5 text-sm text-slate-600">
        {service.advantages.map((a) => (
          <li key={a} className="flex items-center gap-2">
            <span className="text-emerald-500">✅</span>
            {a}
          </li>
        ))}
      </ul>

      <div className="mt-auto pt-5">
        {service.packages.length > 1 ? (
          <label className="block">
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
          <p className="rounded-xl bg-slate-50 px-4 py-3 text-sm font-semibold text-slate-800">
            {formatPackage(pkg.quantity, service.unit_label)}
          </p>
        )}

        <p className={`mt-4 text-3xl font-black tracking-tight ${theme.text}`}>{formatBRL(pkg.price)}</p>

        <button
          type="button"
          onClick={() => onSelect(service, pkg)}
          className={`mt-4 w-full rounded-xl py-3.5 text-sm font-bold text-white shadow-md transition hover:opacity-90 ${theme.button}`}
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
      <div className="flex justify-between">
        <div className="h-4 w-20 rounded bg-slate-200" />
        <div className="h-5 w-16 rounded-full bg-slate-200" />
      </div>
      <div className="mt-4 h-4 w-full rounded bg-slate-200" />
      <div className="mt-2 h-4 w-2/3 rounded bg-slate-200" />
      <div className="mt-5 space-y-2">
        <div className="h-3 w-3/4 rounded bg-slate-100" />
        <div className="h-3 w-2/3 rounded bg-slate-100" />
      </div>
      <div className="mt-6 h-11 w-full rounded-xl bg-slate-100" />
      <div className="mt-4 h-8 w-28 rounded bg-slate-200" />
      <div className="mt-4 h-12 w-full rounded-xl bg-slate-200" />
    </div>
  );
}
