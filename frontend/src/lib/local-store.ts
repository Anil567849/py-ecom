import { useSyncExternalStore } from "react";

/**
 * Tiny localStorage-backed store (token, cart).
 *
 * useSyncExternalStore makes it SSR-safe: the server render (and hydration) uses `initial`,
 * then React switches to the real localStorage value, with no hydration mismatch.
 * It also syncs across browser tabs via the "storage" event.
 */
export function createLocalStore<T>(key: string, initial: T) {
  let cache: { value: T } | null = null;
  const listeners = new Set<() => void>();

  function get(): T {
    if (cache === null) {
      let value = initial;
      try {
        const raw = localStorage.getItem(key);
        if (raw !== null) value = JSON.parse(raw) as T;
      } catch {
        // corrupted value -> fall back to initial
      }
      cache = { value };
    }
    return cache.value;
  }

  function set(value: T) {
    cache = { value };
    if (value === null || value === undefined) localStorage.removeItem(key);
    else localStorage.setItem(key, JSON.stringify(value));
    listeners.forEach((l) => l());
  }

  function subscribe(listener: () => void) {
    listeners.add(listener);
    const onStorage = (e: StorageEvent) => {
      if (e.key === key) {
        cache = null; // another tab changed it
        listener();
      }
    };
    window.addEventListener("storage", onStorage);
    return () => {
      listeners.delete(listener);
      window.removeEventListener("storage", onStorage);
    };
  }

  function useValue(): T {
    return useSyncExternalStore(subscribe, get, () => initial);
  }

  return { get, set, useValue };
}
