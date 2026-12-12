import { proxy } from "@/server/scout-client";
export async function POST(request: Request) {
  return proxy(request, "/runs");
}
export async function GET(request: Request) {
  return proxy(request, "/runs" + new URL(request.url).search);
}
