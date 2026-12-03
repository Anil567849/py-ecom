"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useState } from "react";
import { toast } from "sonner";

import { Badge } from "@/components/ui/badge";
import { Button, buttonVariants } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { formatPrice } from "@/lib/api";
import { useCart } from "@/lib/cart";
import { useProduct } from "@/lib/queries";

export function ProductDetail() {
  // useParams reads the URL, so this component must be inside <Suspense> (cacheComponents)
  const { id } = useParams<{ id: string }>();
  const { data: product, isPending, isError, error } = useProduct(Number(id));
  const [qty, setQty] = useState(1);
  const cart = useCart();

  if (isError) return <p className="text-destructive">{error.message}</p>;
  if (isPending || !product) return <Skeleton className="h-64 w-full" />;

  return (
    <div className="space-y-4">
      <Link href="/" className={buttonVariants({ variant: "ghost" })}>
        ← Back to products
      </Link>
      <Card>
        <CardHeader>
          <CardTitle className="text-2xl">{product.name}</CardTitle>
          <CardDescription>{product.description ?? "No description"}</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex items-center gap-3">
            <span className="text-3xl font-semibold">{formatPrice(product.price)}</span>
            {product.stock > 0 ? (
              <Badge variant="secondary">{product.stock} in stock</Badge>
            ) : (
              <Badge variant="destructive">Out of stock</Badge>
            )}
          </div>
          <div className="flex items-center gap-2">
            <Input
              type="number"
              min={1}
              max={product.stock}
              value={qty}
              onChange={(e) => setQty(Math.max(1, Number(e.target.value)))}
              className="w-20"
            />
            <Button
              disabled={product.stock === 0}
              onClick={() => {
                cart.add(product, qty);
                toast.success(`${qty} × ${product.name} added to cart`);
              }}
            >
              Add to cart
            </Button>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
