import { useCallback, useEffect, useRef, useState } from "react";
import { fetchBalance, fetchPlatforms, fetchQuote, fetchServices } from "../api.js";

function isAbort(err) {
  return err?.name === "AbortError";
}

/** Plataformas habilitadas no backend (com os domínios aceitos para o link). */
export function usePlatforms() {
  const [state, setState] = useState({ platforms: [], loading: true, error: null });

  const load = useCallback((signal) => {
    setState((s) => ({ ...s, loading: true, error: null }));
    fetchPlatforms(signal)
      .then((data) => setState({ platforms: data.platforms || [], loading: false, error: null }))
      .catch((err) => !isAbort(err) && setState({ platforms: [], loading: false, error: err.message }));
  }, []);

  useEffect(() => {
    const ctrl = new AbortController();
    load(ctrl.signal);
    return () => ctrl.abort();
  }, [load]);

  return { ...state, reload: () => load() };
}

// Cache em memória por plataforma, para trocar de aba sem esperar de novo.
const servicesCache = new Map();

/** Serviços de uma plataforma, vindos da API Five (via backend). */
export function useServices(platform) {
  const [state, setState] = useState({ services: [], loading: false, error: null });
  const [nonce, setNonce] = useState(0);

  useEffect(() => {
    if (!platform) return;
    const cached = servicesCache.get(platform);
    if (cached && nonce === 0) {
      setState({ services: cached, loading: false, error: null });
      return;
    }
    const ctrl = new AbortController();
    setState({ services: [], loading: true, error: null });
    fetchServices(platform, ctrl.signal)
      .then((data) => {
        servicesCache.set(platform, data.services || []);
        setState({ services: data.services || [], loading: false, error: null });
      })
      .catch((err) => !isAbort(err) && setState({ services: [], loading: false, error: err.message }));
    return () => ctrl.abort();
  }, [platform, nonce]);

  const reload = useCallback(() => {
    servicesCache.delete(platform);
    setNonce((n) => n + 1);
  }, [platform]);

  return { ...state, reload };
}

/** Saldo do fornecedor. Atualiza ao montar e sob demanda (ex.: após cada compra). */
export function useBalance() {
  const [state, setState] = useState({ visible: false, balance: null, currency: "", loading: true, error: null });
  const ctrlRef = useRef(null);

  const refresh = useCallback((fresh = true) => {
    ctrlRef.current?.abort();
    const ctrl = new AbortController();
    ctrlRef.current = ctrl;
    setState((s) => ({ ...s, loading: true, error: null }));
    fetchBalance({ fresh, signal: ctrl.signal })
      .then((data) =>
        setState({
          visible: !!data.visible,
          balance: data.balance ?? null,
          currency: data.currency || "",
          loading: false,
          error: null,
        })
      )
      .catch((err) => !isAbort(err) && setState((s) => ({ ...s, loading: false, error: err.message })));
  }, []);

  useEffect(() => {
    refresh(true);
    return () => ctrlRef.current?.abort();
  }, [refresh]);

  return { ...state, refresh };
}

/** Cotação calculada no backend, com debounce enquanto o usuário digita a quantidade. */
export function useQuote(serviceId, quantity, enabled) {
  const [state, setState] = useState({ quote: null, loading: false, error: null });

  useEffect(() => {
    if (!enabled || !serviceId || !quantity) {
      setState({ quote: null, loading: false, error: null });
      return;
    }
    const ctrl = new AbortController();
    setState((s) => ({ ...s, loading: true, error: null }));
    const timer = setTimeout(() => {
      fetchQuote({ serviceId, quantity, signal: ctrl.signal })
        .then((quote) => setState({ quote, loading: false, error: null }))
        .catch((err) => !isAbort(err) && setState({ quote: null, loading: false, error: err.message }));
    }, 350);
    return () => {
      clearTimeout(timer);
      ctrl.abort();
    };
  }, [serviceId, quantity, enabled]);

  return state;
}
