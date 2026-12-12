import NextAuth from "next-auth";
import Google from "next-auth/providers/google";
import Credentials from "next-auth/providers/credentials";

export const demo = process.env.DEMO_MODE === "true";

export const { handlers, auth, signIn, signOut } = NextAuth({
  providers: demo
    ? [
        Credentials({
          credentials: {},
          authorize() {
            return { id: crypto.randomUUID(), name: "Demo user" };
          },
        }),
      ]
    : [Google],
  session: { strategy: "jwt", maxAge: 7 * 86400 },
  pages: { signIn: "/sign-in" },
  callbacks: {
    jwt({ token, account, user }) {
      if (account && user) {
        token.sub =
          account.provider === "google"
            ? "google:" + account.providerAccountId
            : "demo:" + user.id;
      }
      return token;
    },
    session({ session, token }) {
      session.user.id = token.sub!;
      return session;
    },
  },
});
