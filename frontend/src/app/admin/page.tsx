"use client";

import { toast } from "sonner";

import { OrderCard } from "@/components/order-card";
import { RequireAuth } from "@/components/require-auth";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { formatPrice } from "@/lib/api";
import { useAllOrders, useAuth, useCreateProduct, useProducts, useUpdateOrderStatus } from "@/lib/queries";

function CreateProductForm() {
  const create = useCreateProduct();

  function onSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    const f = new FormData(form);
    create.mutate(
      {
        name: String(f.get("name")),
        description: String(f.get("description")) || undefined,
        price: Number(f.get("price")),
        stock: Number(f.get("stock")),
      },
      {
        onSuccess: (p) => {
          toast.success(`Created "${p.name}"`);
          form.reset();
        },
      },
    );
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>New product</CardTitle>
      </CardHeader>
      <CardContent>
        <form onSubmit={onSubmit} className="space-y-3">
          <div className="space-y-1">
            <Label htmlFor="name">Name</Label>
            <Input id="name" name="name" required />
          </div>
          <div className="space-y-1">
            <Label htmlFor="description">Description</Label>
            <Input id="description" name="description" />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div className="space-y-1">
              <Label htmlFor="price">Price (₹)</Label>
              <Input id="price" name="price" type="number" step="0.01" required />
            </div>
            <div className="space-y-1">
              <Label htmlFor="stock">Stock</Label>
              <Input id="stock" name="stock" type="number" defaultValue={10} required />
            </div>
          </div>
          {/* server-side validation errors (422) show up here, e.g. "name: String should have at least 2 characters" */}
          {create.error && <p className="text-sm text-destructive">{create.error.message}</p>}
          <Button type="submit" disabled={create.isPending} className="w-full">
            {create.isPending ? "Saving..." : "Create product"}
          </Button>
        </form>
      </CardContent>
    </Card>
  );
}

function ProductsTable() {
  const { data } = useProducts({ limit: 100, sort: "name" });
  return (
    <Card>
      <CardHeader>
        <CardTitle>Products ({data?.total ?? "…"})</CardTitle>
      </CardHeader>
      <CardContent>
        <Table>
          <TableHeader>
            <TableRow>
              <TableHead>ID</TableHead>
              <TableHead>Name</TableHead>
              <TableHead className="text-right">Price</TableHead>
              <TableHead className="text-right">Stock</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {data?.items.map((p) => (
              <TableRow key={p.id}>
                <TableCell>{p.id}</TableCell>
                <TableCell>{p.name}</TableCell>
                <TableCell className="text-right">{formatPrice(p.price)}</TableCell>
                <TableCell className="text-right">{p.stock}</TableCell>
              </TableRow>
            ))}
          </TableBody>
        </Table>
      </CardContent>
    </Card>
  );
}

function AllOrders() {
  const { isAdmin } = useAuth();
  const { data } = useAllOrders(isAdmin);
  const update = useUpdateOrderStatus();

  const move = (id: number, status: "paid" | "shipped") =>
    update.mutate(
      { id, status },
      {
        onSuccess: () => toast.success(`Order #${id} → ${status}`),
        onError: (e) => toast.error(e.message),
      },
    );

  return (
    <div className="space-y-3">
      <h2 className="text-xl font-semibold">All orders ({data?.total ?? "…"})</h2>
      {data?.items.map((o) => (
        <OrderCard
          key={o.id}
          order={o}
          showUser
          actions={
            <>
              {o.status === "pending" && (
                <Button size="sm" onClick={() => move(o.id, "paid")}>
                  Mark paid
                </Button>
              )}
              {o.status === "paid" && (
                <Button size="sm" onClick={() => move(o.id, "shipped")}>
                  Mark shipped
                </Button>
              )}
            </>
          }
        />
      ))}
    </div>
  );
}

export default function AdminPage() {
  return (
    <RequireAuth admin>
      <div className="space-y-6">
        <h1 className="text-2xl font-semibold">Admin</h1>
        <div className="grid gap-6 lg:grid-cols-[360px_1fr]">
          <CreateProductForm />
          <ProductsTable />
        </div>
        <AllOrders />
      </div>
    </RequireAuth>
  );
}
