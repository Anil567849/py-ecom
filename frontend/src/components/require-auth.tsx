"use client";

import Link from "next/link";

import { Skeleton } from "@/components/ui/skeleton";
import { buttonVariants } from "@/components/ui/button";
import { useAuth } from "@/lib/queries";

/** Client-side guard for pages that need a login (the API still enforces it for real). */
export function RequireAuth({ admin = false, children }: { admin?: boolean; children: React.ReactNode }) {
  const { token, user, isAdmin, isLoading } = useAuth();

  if (isLoading) return <Skeleton className="h-40 w-full" />;
  if (!token || !user) {
    return (
      <div className="flex flex-col items-center gap-4 py-20 text-center">
        <p className="text-muted-foreground">Please log in to see this page.</p>
        <Link href="/login" className={buttonVariants()}>
          Login
        </Link>
      </div>
    );
  }
  if (admin && !isAdmin) {
    return <p className="py-20 text-center text-muted-foreground">Admins only.</p>;
  }
  return <>{children}</>;
}
