import { Suspense } from "react";

import { ProductDetail } from "@/components/product-detail";
import { Skeleton } from "@/components/ui/skeleton";

export default function ProductPage() {
  return (
    // ProductDetail reads the [id] from the URL (useParams); with cacheComponents that needs
    // a Suspense boundary so Next.js can prerender the fallback shell.
    <Suspense fallback={<Skeleton className="h-64 w-full" />}>
      <ProductDetail />
    </Suspense>
  );
}
