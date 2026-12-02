import { API_BASE, getCheckoutReturnBase } from "./config.js";

// Toda comunicação com a API Five passa pelo backend Django.
// O frontend nunca vê a chave da API nem calcula o valor cobrado.

const DEFAULT_TIMEOUT_MS = 20000;

export class ApiError extends Error {
  constructor(message, { status, errors } = {}) {
    super(message);
    this.status = status;
    this.errors = errors || {};
  }
}

async function request(path, { method = "GET", body, signal, timeout = DEFAULT_TIMEOUT_MS } = {}) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort("timeout"), timeout);
  signal?.addEventListener("abort", () => controller.abort(signal.reason));

  let res;
  try {
    res = await fetch(`${API_BASE}${path}`, {
      method,
      headers: body ? { "Content-Type": "application/json" } : undefined,
      body: body ? JSON.stringify(body) : undefined,
      signal: controller.signal,
    });
  } catch (err) {
    if (signal?.aborted) throw err; // cancelado por quem chamou: não é erro para o usuário
    if (controller.signal.reason === "timeout") {
      throw new ApiError("O servidor demorou para responder. Tente novamente.", { status: 0 });
    }
    throw new ApiError("Sem conexão com o servidor. Verifique sua internet.", { status: 0 });
  } finally {
    clearTimeout(timer);
  }

  const text = await res.text();
  let json = null;
  try {
    json = text ? JSON.parse(text) : null;
  } catch {
    throw new ApiError(`Resposta inválida do servidor (HTTP ${res.status}).`, { status: res.status });
  }
  if (!res.ok) {
    throw new ApiError(json?.message || json?.error || `Erro HTTP ${res.status}`, {
      status: res.status,
      errors: json?.errors,
    });
  }
  return json;
}

// ------------------------------------------------------------ API Five (via backend)

export function fetchPlatforms(signal) {
  return request("/api/five/platforms", { signal });
}

export function fetchServices(platform, signal) {
  return request(`/api/five/services?platform=${encodeURIComponent(platform)}`, { signal });
}

export function fetchBalance({ fresh = false, signal } = {}) {
  return request(`/api/five/balance${fresh ? "?fresh=1" : ""}`, { signal });
}

export function fetchQuote({ serviceId, quantity, signal }) {
  return request("/api/five/quote", {
    method: "POST",
    body: { service_id: serviceId, quantity },
    signal,
  });
}

// ------------------------------------------------------------ Pedidos e pagamento

export function criarOrder({ serviceId, quantity, link, buyerName, buyerEmail, paymentMethod }) {
  return request("/api/order", {
    method: "POST",
    body: {
      service_id: serviceId,
      quantity,
      link,
      buyer_name: buyerName,
      buyer_email: buyerEmail,
      payment_method: paymentMethod,
    },
  });
}

export async function criarPreference(orderId) {
  const pref = await request("/api/create_preference", {
    method: "POST",
    body: { orderId, return_base_url: getCheckoutReturnBase() },
  });

  const checkoutUrl = pref.init_point || pref.sandbox_init_point;
  if (checkoutUrl) {
    window.location.href = checkoutUrl;
    return pref;
  }

  const detail = pref.detail || pref.raw?.message || pref.error;
  throw new ApiError(detail || "Nenhum link de pagamento disponível");
}

export function confirmarPagamento(paymentId) {
  return request("/payment_status/", { method: "POST", body: { paymentId } });
}
