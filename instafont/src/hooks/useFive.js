import { useCallback, useEffect, useState } from "react";
import { fetchPlatforms, fetchServices } from "../api.js";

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
export function useServices(platform, enabled = true) {
  const [state, setState] = useState({ services: [], loading: false, error: null });
  const [nonce, setNonce] = useState(0);

  useEffect(() => {
    if (!platform || !enabled) {
      setState({ services: [], loading: false, error: null });
      return;
    }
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
  }, [platform, enabled, nonce]);

  const reload = useCallback(() => {
    servicesCache.delete(platform);
    setNonce((n) => n + 1);
  }, [platform]);

  return { ...state, reload };
}
