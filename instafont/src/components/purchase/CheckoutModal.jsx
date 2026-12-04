import { useEffect, useMemo, useState } from "react";
import { criarOrder, criarPreference } from "../../api.js";
import { useToast } from "../ui/Toast.jsx";
import PlatformIcon from "../PlatformIcon.jsx";
import { formatBRL, formatPackage, isLinkAllowed } from "./format.js";

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

/** Checkout enxuto: o cliente vê o que compra, quanto recebe e quanto paga. */
export default function CheckoutModal({ service, pkg: initialPkg, platform, theme, onClose }) {
  const toast = useToast();
  const [quantity, setQuantity] = useState(initialPkg.quantity);
  const [form, setForm] = useState({ link: "", buyerName: "", buyerEmail: "", paymentMethod: "pix" });
  const [touched, setTouched] = useState({});
  const [serverErrors, setServerErrors] = useState({});
  const [submitting, setSubmitting] = useState(false);

  const pkg = service.packages.find((p) => p.quantity === quantity) || initialPkg;

  useEffect(() => {
    const onKey = (e) => e.key === "Escape" && !submitting && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose, submitting]);

  const errors = useMemo(() => {
    const e = {};
    if (!isLinkAllowed(form.link.trim(), platform.domains)) e.link = `Cole o link do seu ${platform.name}.`;
    if (form.buyerName.trim().length < 2) e.buyerName = "Informe seu nome.";
    if (!EMAIL_RE.test(form.buyerEmail.trim())) e.buyerEmail = "Informe um e-mail válido.";
    return e;
  }, [form, platform]);

  const canSubmit = Object.keys(errors).length === 0 && !submitting;

  function update(field, value) {
    setForm((f) => ({ ...f, [field]: value }));
    setServerErrors((s) => ({ ...s, [field]: undefined }));
  }

  const fieldError = (field) => serverErrors[field] || (touched[field] ? errors[field] : null);

  async function handleSubmit(e) {
    e.preventDefault();
    setTouched({ link: true, buyerName: true, buyerEmail: true });
    if (!canSubmit) return;

    setSubmitting(true);
    try {
      const order = await criarOrder({
        serviceId: service.service_id,
        quantity: pkg.quantity,
        link: form.link.trim(),
        buyerName: form.buyerName.trim(),
        buyerEmail: form.buyerEmail.trim(),
        paymentMethod: form.paymentMethod,
      });
      toast.success("Pedido criado! Abrindo o pagamento…");
      await criarPreference(order.orderId);
    } catch (err) {
      const map = { buyer_name: "buyerName", buyer_email: "buyerEmail", payment_method: "paymentMethod" };
      setServerErrors(Object.fromEntries(Object.entries(err.errors || {}).map(([k, v]) => [map[k] || k, v])));
      toast.error(err.message || "Não foi possível concluir o pedido.");
      setSubmitting(false);
    }
  }

  const inputClass = (field) =>
    `w-full rounded-xl border bg-white px-4 py-3 text-sm outline-none transition focus:ring-4 ${
      fieldError(field)
        ? "border-rose-400 focus:ring-rose-100"
        : touched[field] && !errors[field]
          ? "border-emerald-400 focus:ring-emerald-100"
          : "border-slate-200 focus:border-indigo-400 focus:ring-indigo-100"
    }`;

  return (
    <div
      className="fixed inset-0 z-50 flex items-end justify-center bg-slate-950/60 backdrop-blur-sm sm:items-center sm:p-6"
      onClick={() => !submitting && onClose()}
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="checkout-title"
        onClick={(e) => e.stopPropagation()}
        className="max-h-[92vh] w-full max-w-lg overflow-y-auto rounded-t-3xl bg-white shadow-2xl sm:rounded-3xl"
      >
        {/* O que está comprando, quanto recebe e quanto paga */}
        <div className={`relative bg-linear-to-r ${theme.gradient} p-6 text-white`}>
          <button
            type="button"
            onClick={onClose}
            disabled={submitting}
            aria-label="Fechar"
            className="absolute right-4 top-4 flex h-9 w-9 items-center justify-center rounded-full bg-white/15 hover:bg-white/25"
          >
            ✕
          </button>
          <div className="flex items-center gap-3 pr-10">
            <span className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-white/15 ring-1 ring-white/30">
              <PlatformIcon platform={platform.key} className="h-6 w-6" />
            </span>
            <div className="min-w-0">
              <p className="text-xs font-bold text-white/80">
                {service.plan.emoji} Plano {service.plan.label} · Nota {service.score}/100
              </p>
              <h3 id="checkout-title" className="text-lg font-black leading-snug">
                {service.display_name}
              </h3>
            </div>
          </div>
          <div className="mt-5 flex items-end justify-between gap-4">
            {service.packages.length > 1 ? (
              <select
                value={quantity}
                onChange={(e) => setQuantity(Number(e.target.value))}
                disabled={submitting}
                aria-label="Quantidade"
                className="rounded-xl bg-white/15 px-3 py-2 text-sm font-bold text-white outline-none ring-1 ring-white/30 [&>option]:text-slate-900"
              >
                {service.packages.map((p) => (
                  <option key={p.quantity} value={p.quantity}>
                    {formatPackage(p.quantity, service.unit_label)}
                  </option>
                ))}
              </select>
            ) : (
              <span className="text-sm font-bold">{formatPackage(pkg.quantity, service.unit_label)}</span>
            )}
            <span className="text-3xl font-black">{formatBRL(pkg.price)}</span>
          </div>
        </div>

        <form onSubmit={handleSubmit} noValidate className="space-y-4 p-6">
          <Field label={`Link do seu ${platform.name}`} error={fieldError("link")}>
            <input
              type="url"
              inputMode="url"
              autoComplete="off"
              placeholder={theme.linkPlaceholder}
              value={form.link}
              onChange={(e) => update("link", e.target.value)}
              onBlur={() => setTouched((t) => ({ ...t, link: true }))}
              className={inputClass("link")}
            />
          </Field>

          <div className="grid gap-4 sm:grid-cols-2">
            <Field label="Seu nome" error={fieldError("buyerName")}>
              <input
                type="text"
                autoComplete="name"
                maxLength={100}
                value={form.buyerName}
                onChange={(e) => update("buyerName", e.target.value)}
                onBlur={() => setTouched((t) => ({ ...t, buyerName: true }))}
                className={inputClass("buyerName")}
              />
            </Field>
            <Field label="E-mail" error={fieldError("buyerEmail")}>
              <input
                type="email"
                autoComplete="email"
                value={form.buyerEmail}
                onChange={(e) => update("buyerEmail", e.target.value)}
                onBlur={() => setTouched((t) => ({ ...t, buyerEmail: true }))}
                className={inputClass("buyerEmail")}
              />
            </Field>
          </div>

          <fieldset>
            <legend className="mb-2 text-sm font-semibold text-slate-700">Pagamento</legend>
            <div className="grid grid-cols-2 gap-3">
              {[
                ["pix", "Pix"],
                ["card", "Cartão"],
              ].map(([value, label]) => (
                <label
                  key={value}
                  className={`flex cursor-pointer items-center justify-center rounded-xl border px-4 py-3 text-sm font-bold transition ${
                    form.paymentMethod === value ? `border-transparent ring-2 ${theme.ring} ${theme.soft}` : "border-slate-200"
                  }`}
                >
                  <input
                    type="radio"
                    name="paymentMethod"
                    value={value}
                    checked={form.paymentMethod === value}
                    onChange={() => update("paymentMethod", value)}
                    className="sr-only"
                  />
                  {label}
                </label>
              ))}
            </div>
          </fieldset>

          <button
            type="submit"
            disabled={submitting}
            className={`flex w-full items-center justify-center gap-2 rounded-xl py-4 text-base font-bold text-white shadow-md transition hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-60 ${theme.button}`}
          >
            {submitting && <span className="h-4 w-4 animate-spin rounded-full border-2 border-white/40 border-t-white" />}
            {submitting ? "Processando…" : `Pagar ${formatBRL(pkg.price)}`}
          </button>
          <p className="text-center text-xs text-slate-400">🔒 Nunca pedimos sua senha · Pagamento seguro via Mercado Pago</p>
        </form>
      </div>
    </div>
  );
}

function Field({ label, error, children }) {
  return (
    <label className="block">
      <span className="mb-1.5 block text-sm font-semibold text-slate-700">{label}</span>
      {children}
      {error && <span className="mt-1 block text-xs font-medium text-rose-600">{error}</span>}
    </label>
  );
}
