"use client";

import { Card, CardAction, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { StatusBadge } from "@/components/status-badge";
import { formatPrice, type Order } from "@/lib/api";

/** One order with its lines. `actions` = buttons that differ per page (cancel / mark paid...). */
export function OrderCard({ order, actions, showUser }: { order: Order; actions?: React.ReactNode; showUser?: boolean }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2">
          Order #{order.id} <StatusBadge status={order.status} />
        </CardTitle>
        <CardDescription>
          {new Date(order.created_at).toLocaleString()}
          {showUser && ` · user #${order.user_id}`}
        </CardDescription>
        {actions && <CardAction className="flex gap-2">{actions}</CardAction>}
      </CardHeader>
      <CardContent className="space-y-1 text-sm">
        {order.items.map((it) => (
          <div key={it.id} className="flex justify-between">
            <span>
              {it.quantity} × {it.product_name}
            </span>
            <span>{formatPrice(it.unit_price * it.quantity)}</span>
          </div>
        ))}
        <div className="flex justify-between border-t pt-2 font-semibold">
          <span>Total</span>
          <span>{formatPrice(order.total)}</span>
        </div>
      </CardContent>
    </Card>
  );
}
