"use client";

import type { Product } from "@/lib/api";
import { createLocalStore } from "@/lib/local-store";

// Cart lives only in the browser (localStorage). The server gets it at checkout as
// [{product_id, quantity}] and recomputes prices itself.
export type CartItem = { productId: number; name: string; price: number; stock: number; quantity: number };

const cartStore = createLocalStore<CartItem[]>("py-ecom-cart", []);

export function useCart() {
  const items = cartStore.useValue();

  const setQuantity = (productId: number, quantity: number) =>
    cartStore.set(
      items
        .map((i) => (i.productId === productId ? { ...i, quantity: Math.min(quantity, i.stock) } : i))
        .filter((i) => i.quantity > 0),
    );

  const add = (p: Product, quantity = 1) => {
    const existing = items.find((i) => i.productId === p.id);
    if (existing) return setQuantity(p.id, existing.quantity + quantity);
    cartStore.set([
      ...items,
      { productId: p.id, name: p.name, price: p.price, stock: p.stock, quantity: Math.min(quantity, p.stock) },
    ]);
  };

  return {
    items,
    count: items.reduce((n, i) => n + i.quantity, 0),
    total: items.reduce((sum, i) => sum + i.price * i.quantity, 0),
    add,
    setQuantity,
    remove: (productId: number) => setQuantity(productId, 0),
    clear: () => cartStore.set([]),
  };
}
