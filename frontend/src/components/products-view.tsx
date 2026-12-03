"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { toast } from "sonner";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { formatPrice, type ProductSort } from "@/lib/api";
import { useCart } from "@/lib/cart";
import { useProducts } from "@/lib/queries";

const PAGE_SIZE = 8;

/** Wait until the user stops typing for `ms` before using the value (fewer API calls). */
function useDebounced<T>(value: T, ms = 300) {
  const [debounced, setDebounced] = useState(value);
  useEffect(() => {
    const t = setTimeout(() => setDebounced(value), ms);
    return () => clearTimeout(t);
  }, [value, ms]);
  return debounced;
}

export function ProductsView() {
  const [search, setSearch] = useState("");
  const [sort, setSort] = useState<ProductSort>("newest");
  const [page, setPage] = useState(0);
  const q = useDebounced(search);

  const { data, isPending, isError, error, isPlaceholderData } = useProducts({
    q,
    sort,
    skip: page * PAGE_SIZE,
    limit: PAGE_SIZE,
  });
  const cart = useCart();
  const totalPages = data ? Math.max(1, Math.ceil(data.total / PAGE_SIZE)) : 1;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold">Products</h1>
          <p className="text-sm text-muted-foreground">{data ? `${data.total} items` : "Loading..."}</p>
        </div>
        <div className="flex gap-2">
          <Input
            placeholder="Search products..."
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              setPage(0);
            }}
            className="w-56"
          />
          <select
            value={sort}
            onChange={(e) => {
              setSort(e.target.value as ProductSort);
              setPage(0);
            }}
            className="h-8 rounded-lg border bg-background px-2 text-sm"
          >
            <option value="newest">Newest</option>
            <option value="price_asc">Price: low to high</option>
            <option value="price_desc">Price: high to low</option>
            <option value="name">Name</option>
          </select>
        </div>
      </div>

      {isError && <p className="text-destructive">Failed to load products: {error.message}</p>}

      <div className={`grid gap-4 sm:grid-cols-2 lg:grid-cols-4 ${isPlaceholderData ? "opacity-60" : ""}`}>
        {isPending
          ? Array.from({ length: 4 }, (_, i) => <Skeleton key={i} className="h-48" />)
          : data?.items.map((p) => (
              <Card key={p.id} className="flex flex-col">
                <CardHeader>
                  <CardTitle>
                    <Link href={`/products/${p.id}`} className="hover:underline">
                      {p.name}
                    </Link>
                  </CardTitle>
                  <CardDescription className="line-clamp-2">{p.description ?? "No description"}</CardDescription>
                </CardHeader>
                <CardContent className="mt-auto flex items-center justify-between">
                  <span className="text-lg font-semibold">{formatPrice(p.price)}</span>
                  {p.stock > 0 ? (
                    <Badge variant="secondary">{p.stock} in stock</Badge>
                  ) : (
                    <Badge variant="destructive">Out of stock</Badge>
                  )}
                </CardContent>
                <CardFooter>
                  <Button
                    className="w-full"
                    disabled={p.stock === 0}
                    onClick={() => {
                      cart.add(p);
                      toast.success(`${p.name} added to cart`);
                    }}
                  >
                    Add to cart
                  </Button>
                </CardFooter>
              </Card>
            ))}
      </div>

      {data && data.items.length === 0 && <p className="text-center text-muted-foreground">No products found.</p>}

      <div className="flex items-center justify-center gap-3">
        <Button variant="outline" disabled={page === 0} onClick={() => setPage((p) => p - 1)}>
          Previous
        </Button>
        <span className="text-sm text-muted-foreground">
          Page {page + 1} of {totalPages}
        </span>
        <Button variant="outline" disabled={page + 1 >= totalPages} onClick={() => setPage((p) => p + 1)}>
          Next
        </Button>
      </div>
    </div>
  );
}
