import { auth, signOut, demo } from "@/server/auth";
import { redirect } from "next/navigation";
import Link from "next/link";
import { LogOut, Settings2 } from "lucide-react";
import { Brand } from "@/app/brand";

export default async function Shell({
  children,
}: {
  children: React.ReactNode;
}) {
  const session = await auth();
  if (!session?.user) redirect("/sign-in");
  return (
    <>
      <header>
        <nav>
          <Link href="/runs">
            <Brand />
          </Link>
          {demo && <small className="badge">Demo · synthetic data</small>}
          <Link href="/settings" className="settings">
            <Settings2 size={18} />
            <span>Preferences</span>
          </Link>
          <div className="avatar" title={session.user.name || "Account"}>
            {session.user.name?.slice(0, 1)}
          </div>
          <form
            action={async () => {
              "use server";
              await signOut({ redirectTo: "/sign-in" });
            }}
          >
            <button className="icon" title="Sign out">
              <LogOut size={18} />
            </button>
          </form>
        </nav>
      </header>
      <main>{children}</main>
    </>
  );
}
