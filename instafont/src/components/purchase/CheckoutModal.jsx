import { useEffect, useMemo, useState } from "react";
import { criarOrder, criarPreference } from "../../api.js";
import { useQuote } from "../../hooks/useFive.js";
import { useToast } from "../ui/Toast.jsx";
import PlatformIcon from "../PlatformIcon.jsx";
import { estimateAmount, formatBalance, formatBRL, formatNumber, isLinkAllowed } from "./format.js";

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export default function CheckoutModal({ service, platform, theme, balance, onClose }) {
  const toast = useToast();
  const [form, setForm] = useState({
    link: "",
    quantity: String(service.min),
    buyerName: "",
    buyerEmail: "",
    paymentMethod: "pix",
  });
  const [touched, setTouched] = useState({});
  const [serverErrors, setServerErrors] = useState({});
  const [submitting, setSubmitting] = useState(false);

  // Fecha com ESC
  useEffect(() => {
    const onKey = (e) => e.key === "Escape" && !submitting && onClose();
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose, submitting]);

  const quantity = Number.parseInt(form.quantity, 10);

  const errors = useMemo(() => {
    const e = {};
    if (!isLinkAllowed(form.link.trim(), platform.domains)) e.link = `Informe um link válido do ${platform.name}.`;
    if (!Number.isInteger(quantity) || quantity < service.min || quantity > service.max) {
      e.quantity = `Entre ${formatNumber(service.min)} e ${formatNumber(service.max)}.`;
    }
    if (form.buyerName.trim().length < 2) e.buyerName = "Informe seu nome.";
    if (!EMAIL_RE.test(form.buyerEmail.trim())) e.buyerEmail = "Informe um e-mail válido.";
    return e;
  }, [form, quantity, service, platform]);

  const quantityValid = !errors.quantity;
  const { quote, loading: quoting, error: quoteError } = useQuote(service.service_id, quantityValid ? quantity : null, true);

  const estimate = quantityValid ? estimateAmount(service.rate, quantity) : null;
  const shownAmount = quote?.amount ?? estimate;
  const insufficient = quote?.sufficient === false;
  const canSubmit = Object.keys(errors).length === 0 && !insufficient && !submitting;

  function update(field, value) {
    setForm((f) => ({ ...f, [field]: value }));
    setServerErrors((s) => ({ ...s, [field]: undefined }));
  }

  function fieldError(field) {
    return serverErrors[field] || (touched[field] ? errors[field] : null);
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setTouched({ link: true, quantity: true, buyerName: true, buyerEmail: true });
    if (!canSubmit) return;

    setSubmitting(true);
    try {
      const order = await criarOrder({
        serviceId: service.service_id,
        quantity,
        link: form.link.trim(),
        buyerName: form.buyerName.trim(),
        buyerEmail: form.buyerEmail.trim(),
        paymentMethod: form.paymentMethod,
      });
      toast.success(`Pedido #${order.orderId} criado (${formatBRL(order.amount)}). Abrindo o pagamento…`);
      balance.refresh(true);
      await criarPreference(order.orderId);
    } catch (err) {
      const map = { service_id: "service", buyer_name: "buyerName", buyer_email: "buyerEmail", payment_method: "paymentMethod" };
      const fieldErrors = Object.fromEntries(Object.entries(err.errors || {}).map(([k, v]) => [map[k] || k, v]));
      setServerErrors(fieldErrors);
      toast.error(err.message || "Não foi possível concluir o pedido.");
      if (err.status === 409) balance.refresh(true);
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
        className="max-h-[92vh] w-full max-w-4xl overflow-y-auto rounded-t-3xl bg-white shadow-2xl sm:rounded-3xl"
      >
        {/* Cabeçalho com os dados do serviço vindos da API Five */}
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
              <p className="text-xs font-semibold uppercase tracking-wider text-white/75">{service.category}</p>
              <h3 id="checkout-title" className="text-lg font-black leading-snug">
                {service.name}
              </h3>
            </div>
          </div>
          <dl className="mt-5 grid grid-cols-2 gap-3 text-sm sm:grid-cols-4">
            {[
              ["Service ID", service.service_id],
              ["Preço / 1.000", formatBRL(service.rate)],
              ["Mínimo", formatNumber(service.min)],
              ["Máximo", formatNumber(service.max)],
            ].map(([label, value]) => (
              <div key={label} className="rounded-xl bg-white/10 px-3 py-2 ring-1 ring-white/20">
                <dt className="text-[11px] text-white/70">{label}</dt>
                <dd className="font-bold">{value}</dd>
              </div>
            ))}
          </dl>
        </div>

        <form onSubmit={handleSubmit} noValidate className="grid gap-8 p-6 md:grid-cols-5">
          {/* Dados do pedido */}
          <div className="space-y-4 md:col-span-3">
            <Field label="Link do perfil ou publicação" error={fieldError("link")}>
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

            <Field label="Quantidade" error={fieldError("quantity")} hint={`De ${formatNumber(service.min)} a ${formatNumber(service.max)}`}>
              <input
                type="number"
                inputMode="numeric"
                min={service.min}
                max={service.max}
                step={1}
                value={form.quantity}
                onChange={(e) => update("quantity", e.target.value)}
                onBlur={() => setTouched((t) => ({ ...t, quantity: true }))}
                className={inputClass("quantity")}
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
              <legend className="mb-2 text-sm font-semibold text-slate-700">Forma de pagamento</legend>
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
          </div>

          {/* Resumo calculado no backend */}
          <aside className="md:col-span-2">
            <div className="rounded-2xl bg-slate-50 p-5 ring-1 ring-slate-200 md:sticky md:top-4">
              <h4 className="text-sm font-bold uppercase tracking-wider text-slate-500">Resumo</h4>
              <dl className="mt-4 space-y-3 text-sm">
                <Row label="Preço por 1.000" value={formatBRL(quote?.unit_rate ?? service.rate)} />
                <Row label="Quantidade" value={quantityValid ? formatNumber(quantity) : "—"} />
                <div className="border-t border-slate-200 pt-3">
                  <Row
                    label="Valor do pedido"
                    value={
                      <span className={`text-xl font-black ${theme.text} ${quoting ? "opacity-60" : ""}`}>
                        {shownAmount != null ? formatBRL(shownAmount) : "—"}
                      </span>
                    }
                  />
                  {quoting && <p className="mt-1 text-right text-[11px] text-slate-400">calculando…</p>}
                </div>

                {balance.visible && (
                  <div className="space-y-3 border-t border-slate-200 pt-3">
                    <Row
                      label="Saldo disponível"
                      value={balance.loading && !quote ? <Shimmer /> : formatBalance(quote?.balance ?? balance.balance, balance.currency)}
                    />
                    <Row label="Consumo de saldo" value={quote?.cost != null ? formatBalance(quote.cost, balance.currency) : "—"} />
                    <Row
                      label="Saldo restante"
                      value={
                        <span className={insufficient ? "font-bold text-rose-600" : "font-bold text-emerald-600"}>
                          {quote?.balance_after != null ? formatBalance(quote.balance_after, balance.currency) : "—"}
                        </span>
                      }
                    />
                  </div>
                )}
              </dl>

              {insufficient && (
                <p role="alert" className="mt-4 rounded-xl bg-rose-50 px-3 py-2 text-xs font-medium text-rose-700">
                  No momento não temos capacidade para essa quantidade. Tente uma quantidade menor ou volte mais tarde.
                </p>
              )}
              {quoteError && !insufficient && (
                <p className="mt-4 rounded-xl bg-amber-50 px-3 py-2 text-xs font-medium text-amber-700">{quoteError}</p>
              )}

              <button
                type="submit"
                disabled={!canSubmit}
                className={`mt-5 flex w-full items-center justify-center gap-2 rounded-xl py-3.5 text-sm font-bold text-white shadow-md transition hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-50 ${theme.button}`}
              >
                {submitting && <span className="h-4 w-4 animate-spin rounded-full border-2 border-white/40 border-t-white" />}
                {submitting ? "Processando…" : "Ir para o pagamento"}
              </button>
              <p className="mt-3 text-center text-[11px] text-slate-400">🔒 Nunca pedimos sua senha. Pagamento via Mercado Pago.</p>
            </div>
          </aside>
        </form>
      </div>
    </div>
  );
}

function Field({ label, error, hint, children }) {
  return (
    <label className="block">
      <span className="mb-1.5 flex items-baseline justify-between text-sm font-semibold text-slate-700">
        {label}
        {hint && <span className="text-xs font-normal text-slate-400">{hint}</span>}
      </span>
      {children}
      {error && <span className="mt-1 block text-xs font-medium text-rose-600">{error}</span>}
    </label>
  );
}

function Row({ label, value }) {
  return (
    <div className="flex items-center justify-between gap-3">
      <dt className="text-slate-500">{label}</dt>
      <dd className="text-right font-semibold text-slate-900">{value}</dd>
    </div>
  );
}

function Shimmer() {
  return <span className="inline-block h-4 w-16 animate-pulse rounded bg-slate-200" />;
}
