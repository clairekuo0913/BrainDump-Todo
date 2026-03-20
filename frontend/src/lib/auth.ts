import NextAuth from "next-auth";
import Google from "next-auth/providers/google";

const BACKEND_URL =
  process.env.NEXT_PUBLIC_BACKEND_URL || "http://localhost:8000";

export const { handlers, signIn, signOut, auth } = NextAuth({
  providers: [
    Google({
      clientId: process.env.GOOGLE_CLIENT_ID!,
      clientSecret: process.env.GOOGLE_CLIENT_SECRET!,
      authorization: {
        params: {
          scope:
            "openid email profile https://www.googleapis.com/auth/calendar.readonly",
          access_type: "offline",
          prompt: "consent",
        },
      },
    }),
  ],
  callbacks: {
    async jwt({ token, account }) {
      if (account) {
        // First login — register with backend
        try {
          const res = await fetch(`${BACKEND_URL}/api/auth/register`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              email: token.email,
              name: token.name,
              google_token: account.access_token,
            }),
          });
          const data = await res.json();
          if (!res.ok) {
            console.error("Backend register error:", res.status, data);
          } else {
            token.backendToken = data.access_token;
            token.userId = data.user.id;
            token.hasNotion = data.user.has_notion;
          }
        } catch (e) {
          console.error("Backend registration failed:", e);
        }
      }
      return token;
    },
    async session({ session, token }) {
      session.backendToken = token.backendToken as string;
      session.userId = token.userId as string;
      session.hasNotion = token.hasNotion as boolean;
      return session;
    },
  },
  pages: {
    signIn: "/login",
  },
});
