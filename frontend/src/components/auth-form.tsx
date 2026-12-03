"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { toast } from "sonner";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useLogin, useRegister } from "@/lib/queries";

export function AuthForm({ mode }: { mode: "login" | "register" }) {
  const router = useRouter();
  const login = useLogin();
  const register = useRegister();
  const isRegister = mode === "register";
  const pending = login.isPending || register.isPending;
  const error = login.error ?? register.error;

  async function onSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    const email = String(f.get("email"));
    const password = String(f.get("password"));
    try {
      if (isRegister) {
        await register.mutateAsync({ email, password, full_name: String(f.get("full_name")) || undefined });
      }
      await login.mutateAsync({ email, password }); // after register, log straight in
      toast.success(isRegister ? "Account created" : "Welcome back!");
      router.push("/");
    } catch {
      // error is shown below from the mutation state
    }
  }

  return (
    <Card className="mx-auto w-full max-w-sm">
      <CardHeader>
        <CardTitle>{isRegister ? "Create an account" : "Login"}</CardTitle>
        <CardDescription>
          {isRegister ? "Register as a customer." : "Use your email and password."}
        </CardDescription>
      </CardHeader>
      <form onSubmit={onSubmit}>
        <CardContent className="space-y-4">
          {isRegister && (
            <div className="space-y-2">
              <Label htmlFor="full_name">Full name</Label>
              <Input id="full_name" name="full_name" placeholder="Anil Kumar" />
            </div>
          )}
          <div className="space-y-2">
            <Label htmlFor="email">Email</Label>
            <Input id="email" name="email" type="email" required placeholder="you@example.com" />
          </div>
          <div className="space-y-2">
            <Label htmlFor="password">Password</Label>
            <Input id="password" name="password" type="password" required minLength={isRegister ? 8 : 1} />
          </div>
          {error && <p className="text-sm text-destructive">{error.message}</p>}
        </CardContent>
        <CardFooter className="mt-6 flex flex-col gap-3">
          <Button type="submit" className="w-full" disabled={pending}>
            {pending ? "Please wait..." : isRegister ? "Register" : "Login"}
          </Button>
          <p className="text-sm text-muted-foreground">
            {isRegister ? "Already have an account? " : "No account yet? "}
            <Link href={isRegister ? "/login" : "/register"} className="underline">
              {isRegister ? "Login" : "Register"}
            </Link>
          </p>
        </CardFooter>
      </form>
    </Card>
  );
}
