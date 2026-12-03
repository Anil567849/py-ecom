import { createLocalStore } from "@/lib/local-store";

export const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

// ---------- Types (mirror the FastAPI Pydantic schemas) ----------
export type Page<T> = { items: T[]; total: number; skip: number; limit: number };

export type Product = {
  id: number;
  name: string;
  description: string | null;
  price: number;
  stock: number;
  created_at: string;
  updated_at: string;
};

export type ProductSort = "newest" | "price_asc" | "price_desc" | "name";
export type ProductFilters = { q?: string; sort?: ProductSort; skip?: number; limit?: number };

export type User = {
  id: number;
  email: string;
  full_name: string | null;
  role: "customer" | "admin";
  is_active: boolean;
  created_at: string;
};

export type OrderStatus = "pending" | "paid" | "shipped" | "cancelled";

export type Order = {
  id: number;
  user_id: number;
  status: OrderStatus;
  total: number;
  created_at: string;
  items: { id: number; product_id: number; product_name: string; quantity: number; unit_price: number }[];
};

// ---------- Auth token (localStorage) ----------
// Simple for learning. In production prefer an httpOnly cookie (not readable by JS, so XSS can't steal it).
export const tokenStore = createLocalStore<string | null>("py-ecom-token", null);

// ---------- Fetch wrapper ----------
export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
  }
}

type ValidationError = { loc: (string | number)[]; msg: string };

/** FastAPI errors: {"detail": "text"} or, for 422, {"detail": [{loc, msg}, ...]} */
function errorMessage(detail: unknown, status: number): string {
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return (detail as ValidationError[]).map((e) => `${e.loc.at(-1)}: ${e.msg}`).join(", ");
  }
  return `Request failed (${status})`;
}

type Options = {
  method?: "GET" | "POST" | "PATCH" | "DELETE";
  body?: unknown; // sent as JSON
  form?: Record<string, string>; // sent as x-www-form-urlencoded (OAuth2 login)
  params?: Record<string, string | number | undefined>;
};

export async function api<T>(path: string, { method = "GET", body, form, params }: Options = {}): Promise<T> {
  const url = new URL(`${API_URL}/api${path}`);
  for (const [k, v] of Object.entries(params ?? {})) {
    if (v !== undefined && v !== "") url.searchParams.set(k, String(v));
  }

  const headers: Record<string, string> = {};
  const token = tokenStore.get();
  if (token) headers.Authorization = `Bearer ${token}`;

  let payload: BodyInit | undefined;
  if (form) {
    payload = new URLSearchParams(form);
  } else if (body !== undefined) {
    headers["Content-Type"] = "application/json";
    payload = JSON.stringify(body);
  }

  const res = await fetch(url, { method, headers, body: payload });
  if (res.status === 204) return undefined as T;

  const data = await res.json().catch(() => null);
  if (!res.ok) {
    if (res.status === 401 && token) tokenStore.set(null); // expired/invalid token -> log out
    throw new ApiError(res.status, errorMessage(data?.detail, res.status));
  }
  return data as T;
}

export const formatPrice = (n: number) =>
  new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR" }).format(n);
