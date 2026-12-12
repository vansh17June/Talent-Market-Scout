import { proxy } from "@/server/scout-client";

async function run(
  request: Request,
  { params }: { params: Promise<{ path: string[] }> },
) {
  const path = (await params).path.join("/");
  const allowed =
    request.method === "POST"
      ? /^[a-f0-9-]{36}\/resume$/
      : /^[a-f0-9-]{36}(\/export)?$/;
  if (!allowed.test(path)) return new Response(null, { status: 404 });
  return proxy(request, "/runs/" + path + new URL(request.url).search);
}
export { run as GET, run as POST };
