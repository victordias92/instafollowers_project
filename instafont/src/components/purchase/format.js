// O valor cobrado é em reais (Mercado Pago). O saldo do fornecedor usa a moeda que a API Five informar.
export function formatBRL(value) {
  const n = Number(value);
  if (!Number.isFinite(n)) return "—";
  return n.toLocaleString("pt-BR", { style: "currency", currency: "BRL" });
}

export function formatBalance(value, currency) {
  const n = Number(value);
  if (!Number.isFinite(n)) return "—";
  const code = /^[A-Z]{3}$/.test(currency || "") ? currency : null;
  return code
    ? n.toLocaleString("pt-BR", { style: "currency", currency: code })
    : n.toLocaleString("pt-BR", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

export function formatNumber(value) {
  return Number(value).toLocaleString("pt-BR");
}

/** Estimativa local só para feedback instantâneo; o valor oficial vem da cotação do backend. */
export function estimateAmount(ratePer1000, quantity) {
  const total = (Number(ratePer1000) / 1000) * Number(quantity);
  return Number.isFinite(total) ? Math.max(Math.ceil(total * 100) / 100, 0.01) : null;
}

export function isLinkAllowed(link, domains = []) {
  try {
    const url = new URL(link);
    if (!["http:", "https:"].includes(url.protocol)) return false;
    const host = url.hostname.toLowerCase();
    return domains.some((d) => host === d || host.endsWith(`.${d}`));
  } catch {
    return false;
  }
}
