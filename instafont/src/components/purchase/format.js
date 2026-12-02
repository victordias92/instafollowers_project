export function formatBRL(value) {
  const n = Number(value);
  if (!Number.isFinite(n)) return "—";
  return n.toLocaleString("pt-BR", { style: "currency", currency: "BRL" });
}

export function formatNumber(value) {
  return Number(value).toLocaleString("pt-BR");
}

/** "1.000 Seguidores" */
export function formatPackage(quantity, unitLabel) {
  return `${formatNumber(quantity)} ${unitLabel}`;
}

/** Pacote em destaque: 1.000 quando existir; senão o do meio da lista. */
export function defaultPackage(packages) {
  return packages.find((p) => p.quantity === 1000) || packages[Math.floor((packages.length - 1) / 2)];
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
