"use client";

import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api, tokenStore, type Order, type OrderStatus, type Page, type Product, type ProductFilters, type User } from "@/lib/api";

// Query keys in one place: invalidating ["orders"] refetches every orders query.
export const qk = {
  products: (f: ProductFilters) => ["products", f] as const,
  product: (id: number) => ["products", "detail", id] as const,
  me: (token: string | null) => ["me", token] as const,
  myOrders: ["orders", "mine"] as const,
  allOrders: ["orders", "all"] as const,
};

// ---------- Products ----------
export function useProducts(filters: ProductFilters) {
  return useQuery({
    queryKey: qk.products(filters),
    queryFn: () => api<Page<Product>>("/products", { params: filters }),
    placeholderData: keepPreviousData, // keep showing old results while the next page loads
  });
}

export function useProduct(id: number) {
  return useQuery({
    queryKey: qk.product(id),
    queryFn: () => api<Product>(`/products/${id}`),
    enabled: Number.isInteger(id) && id > 0,
  });
}

export type ProductInput = { name: string; description?: string; price: number; stock: number };

export function useCreateProduct() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: ProductInput) => api<Product>("/products", { method: "POST", body: data }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["products"] }),
  });
}

// ---------- Auth ----------
export function useMe() {
  const token = tokenStore.useValue();
  return useQuery({
    queryKey: qk.me(token),
    queryFn: () => api<User>("/auth/me"),
    enabled: !!token, // only when logged in
    staleTime: 5 * 60_000,
  });
}

export function useAuth() {
  const token = tokenStore.useValue();
  const me = useMe();
  const qc = useQueryClient();
  return {
    token,
    user: token ? me.data : undefined,
    isLoading: !!token && me.isLoading,
    isAdmin: me.data?.role === "admin",
    logout: () => {
      tokenStore.set(null);
      qc.removeQueries({ queryKey: ["orders"] });
      qc.removeQueries({ queryKey: ["me"] });
    },
  };
}

export function useLogin() {
  return useMutation({
    // OAuth2 password flow: form data with `username` (= email) and `password`
    mutationFn: (v: { email: string; password: string }) =>
      api<{ access_token: string }>("/auth/login", {
        method: "POST",
        form: { username: v.email, password: v.password },
      }),
    onSuccess: (data) => tokenStore.set(data.access_token), // useMe() refetches with the new token
  });
}

export function useRegister() {
  return useMutation({
    mutationFn: (v: { email: string; password: string; full_name?: string }) =>
      api<User>("/auth/register", { method: "POST", body: v }),
  });
}

// ---------- Orders ----------
export function useMyOrders() {
  const token = tokenStore.useValue();
  return useQuery({
    queryKey: qk.myOrders,
    queryFn: () => api<Page<Order>>("/orders", { params: { limit: 50 } }),
    enabled: !!token,
  });
}

export function useAllOrders(enabled: boolean) {
  return useQuery({
    queryKey: qk.allOrders,
    queryFn: () => api<Page<Order>>("/orders/all", { params: { limit: 50 } }),
    enabled,
  });
}

export function usePlaceOrder() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (items: { product_id: number; quantity: number }[]) =>
      api<Order>("/orders", { method: "POST", body: { items } }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["orders"] });
      qc.invalidateQueries({ queryKey: ["products"] }); // stock changed
    },
  });
}

export function useCancelOrder() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: number) => api<Order>(`/orders/${id}/cancel`, { method: "POST" }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["orders"] });
      qc.invalidateQueries({ queryKey: ["products"] }); // stock restored
    },
  });
}

export function useUpdateOrderStatus() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (v: { id: number; status: Exclude<OrderStatus, "pending" | "cancelled"> }) =>
      api<Order>(`/orders/${v.id}/status`, { method: "PATCH", body: { status: v.status } }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["orders"] }),
  });
}
