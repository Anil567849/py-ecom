"use client";

import { toast } from "sonner";

import { OrderCard } from "@/components/order-card";
import { RequireAuth } from "@/components/require-auth";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { useCancelOrder, useMyOrders } from "@/lib/queries";

function MyOrders() {
  const { data, isPending, isError, error } = useMyOrders();
  const cancel = useCancelOrder();

  if (isPending) return <Skeleton className="h-40 w-full" />;
  if (isError) return <p className="text-destructive">{error.message}</p>;

  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-semibold">My orders ({data.total})</h1>
      {data.items.length === 0 && <p className="text-muted-foreground">No orders yet.</p>}
      {data.items.map((o) => (
        <OrderCard
          key={o.id}
          order={o}
          actions={
            o.status === "pending" && (
              <Button
                variant="destructive"
                size="sm"
                disabled={cancel.isPending}
                onClick={() =>
                  cancel.mutate(o.id, {
                    onSuccess: () => toast.success(`Order #${o.id} cancelled, stock restored`),
                    onError: (e) => toast.error(e.message),
                  })
                }
              >
                Cancel
              </Button>
            )
          }
        />
      ))}
    </div>
  );
}

export default function OrdersPage() {
  return (
    <RequireAuth>
      <MyOrders />
    </RequireAuth>
  );
}
