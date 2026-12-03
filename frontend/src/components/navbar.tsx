"use client";

import { ShoppingCart } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";

import { Badge } from "@/components/ui/badge";
import { Button, buttonVariants } from "@/components/ui/button";
import { useCart } from "@/lib/cart";
import { useAuth } from "@/lib/queries";

export function Navbar() {
  const { user, isAdmin, logout } = useAuth();
  const { count } = useCart();
  const router = useRouter();

  return (
    <header className="border-b bg-background/80 backdrop-blur sticky top-0 z-10">
      <nav className="mx-auto flex h-14 max-w-6xl items-center gap-1 px-4">
        <Link href="/" className="mr-4 font-semibold tracking-tight">
          🛍️ py-ecom
        </Link>
        <Link href="/" className={buttonVariants({ variant: "ghost" })}>
          Products
        </Link>
        {user && (
          <Link href="/orders" className={buttonVariants({ variant: "ghost" })}>
            My orders
          </Link>
        )}
        {isAdmin && (
          <Link href="/admin" className={buttonVariants({ variant: "ghost" })}>
            Admin
          </Link>
        )}

        <div className="ml-auto flex items-center gap-2">
          <Link href="/cart" className={buttonVariants({ variant: "outline" })}>
            <ShoppingCart />
            Cart
            {count > 0 && <Badge>{count}</Badge>}
          </Link>
          {user ? (
            <>
              <span className="hidden text-sm text-muted-foreground sm:inline">
                {user.email}
                {isAdmin && " (admin)"}
              </span>
              <Button
                variant="ghost"
                onClick={() => {
                  logout();
                  router.push("/");
                }}
              >
                Logout
              </Button>
            </>
          ) : (
            <>
              <Link href="/login" className={buttonVariants({ variant: "ghost" })}>
                Login
              </Link>
              <Link href="/register" className={buttonVariants()}>
                Register
              </Link>
            </>
          )}
        </div>
      </nav>
    </header>
  );
}
