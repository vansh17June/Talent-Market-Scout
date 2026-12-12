import "server-only";
import { SignJWT } from "jose";
import { auth } from "./auth";
import { redirect } from "next/navigation";

export async function scout(path: string, init?: RequestInit) {
  const session = await auth();
  if (!session?.user?.id) redirect("/sign-in");
  const secret = process.env.INTERNAL_API_SECRET;
  if (!secret || secret.length < 32) throw new Error("Set INTERNAL_API_SECRET");
  const token = await new SignJWT({})
    .setProtectedHeader({ alg: "HS256" })
    .setSubject(session.user.id)
    .setIssuer("scout-web")
    .setAudience("scout")
    .setIssuedAt()
    .setExpirationTime("45s")
    .sign(new TextEncoder().encode(secret));
  return fetch(new URL(path, process.env.SCOUT_API_URL), {
    ...init,
    cache: "no-store",
    headers: {
      Authorization: "Bearer " + token,
      "Content-Type": "application/json",
    },
    signal: AbortSignal.timeout(15000),
  });
}

export async function proxy(request: Request, path: string) {
  const write = request.method !== "GET";
  if (
    write &&
    request.headers.get("origin") !== new URL(process.env.AUTH_URL!).origin
  ) {
    return new Response(null, { status: 403 });
  }
  const body = write ? await request.text() : undefined;
  if (body && body.length > 8192) return new Response(null, { status: 413 });
  const response = await scout(path, { method: request.method, body });
  const headers = new Headers({ "Cache-Control": "private, no-store" });
  for (const name of ["Content-Type", "Content-Disposition"]) {
    const value = response.headers.get(name);
    if (value) headers.set(name, value);
  }
  return new Response(response.body, { status: response.status, headers });
}
