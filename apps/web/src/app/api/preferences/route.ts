import { proxy } from "@/server/scout-client";
function preferences(request: Request) {
  return proxy(request, "/me/preferences");
}
export { preferences as GET, preferences as PATCH, preferences as DELETE };
