import { auth, signIn, demo } from "@/server/auth";
import { redirect } from "next/navigation";
import { Brand, Scope } from "@/app/brand";
import { ArrowRight } from "lucide-react";

export default async function Login() {
  if ((await auth())?.user) redirect("/runs");
  return (
    <main className="login">
      <section>
        <Brand />
        <h1>What does it take to hire here?</h1>
        <p>
          Explore open roles, salary ranges and in-demand skills in a market of
          your choice.
        </p>
        <form
          action={async () => {
            "use server";
            await signIn(demo ? "credentials" : "google", {
              redirectTo: "/runs",
            });
          }}
        >
          <button>
            {demo ? "Open demo workspace" : "Continue with Google"}{" "}
            <ArrowRight size={18} />
          </button>
        </form>
        {demo && (
          <small>
            Demo sessions use fictional listings and a temporary account.
          </small>
        )}
      </section>
      <aside>
        <Scope />
      </aside>
    </main>
  );
}
