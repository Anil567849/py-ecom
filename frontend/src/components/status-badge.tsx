import { Badge } from "@/components/ui/badge";
import type { OrderStatus } from "@/lib/api";

const variants: Record<OrderStatus, "default" | "secondary" | "outline" | "destructive"> = {
  pending: "outline",
  paid: "secondary",
  shipped: "default",
  cancelled: "destructive",
};

export function StatusBadge({ status }: { status: OrderStatus }) {
  return <Badge variant={variants[status]}>{status}</Badge>;
}
