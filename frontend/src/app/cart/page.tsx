"use client";

import { Minus, Plus, Trash2 } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { toast } from "sonner";

import { Button, buttonVariants } from "@/components/ui/button";
import { Card, CardContent, CardFooter, CardHeader, CardTitle } from "@/components/ui/card";
import { Separator } from "@/components/ui/separator";
import { formatPrice } from "@/lib/api";
import { useCart } from "@/lib/cart";
import { useAuth, usePlaceOrder } from "@/lib/queries";

export default function CartPage() {
  const cart = useCart();
  const { user } = useAuth();
  const placeOrder = usePlaceOrder();
  const router = useRouter();

  function checkout() {
    placeOrder.mutate(
      cart.items.map((i) => ({ product_id: i.productId, quantity: i.quantity })),
      {
        onSuccess: (order) => {
          cart.clear();
          toast.success(`Order #${order.id} placed: ${formatPrice(order.total)}`);
          router.push("/orders");
        },
        onError: (err) => toast.error(err.message), // e.g. 409 "Not enough stock..."
      },
    );
  }

  if (cart.items.length === 0) {
    return (
      <div className="flex flex-col items-center gap-4 py-20 text-center">
        <p className="text-muted-foreground">Your cart is empty.</p>
        <Link href="/" className={buttonVariants()}>
          Browse products
        </Link>
      </div>
    );
  }

  return (
    <Card className="mx-auto max-w-2xl">
      <CardHeader>
        <CardTitle>Cart</CardTitle>
      </CardHeader>
      <CardContent className="space-y-3">
        {cart.items.map((i) => (
          <div key={i.productId} className="flex items-center gap-3">
            <div className="flex-1">
              <p className="font-medium">{i.name}</p>
              <p className="text-sm text-muted-foreground">{formatPrice(i.price)} each</p>
            </div>
            <div className="flex items-center gap-1">
              <Button size="icon-sm" variant="outline" onClick={() => cart.setQuantity(i.productId, i.quantity - 1)}>
                <Minus />
              </Button>
              <span className="w-8 text-center">{i.quantity}</span>
              <Button
                size="icon-sm"
                variant="outline"
                disabled={i.quantity >= i.stock}
                onClick={() => cart.setQuantity(i.productId, i.quantity + 1)}
              >
                <Plus />
              </Button>
            </div>
            <span className="w-24 text-right font-medium">{formatPrice(i.price * i.quantity)}</span>
            <Button size="icon-sm" variant="ghost" onClick={() => cart.remove(i.productId)}>
              <Trash2 />
            </Button>
          </div>
        ))}
        <Separator />
        <div className="flex justify-between text-lg font-semibold">
          <span>Total</span>
          <span>{formatPrice(cart.total)}</span>
        </div>
        <p className="text-xs text-muted-foreground">Final price is calculated by the server at checkout.</p>
      </CardContent>
      <CardFooter className="justify-end gap-2">
        <Button variant="ghost" onClick={cart.clear}>
          Clear
        </Button>
        {user ? (
          <Button onClick={checkout} disabled={placeOrder.isPending}>
            {placeOrder.isPending ? "Placing order..." : "Place order"}
          </Button>
        ) : (
          <Link href="/login" className={buttonVariants()}>
            Login to checkout
          </Link>
        )}
      </CardFooter>
    </Card>
  );
}
