import "next-auth";

declare module "next-auth" {
  interface Session {
    backendToken: string;
    userId: string;
    hasNotion: boolean;
  }
}

declare module "next-auth/jwt" {
  interface JWT {
    backendToken?: string;
    userId?: string;
    hasNotion?: boolean;
  }
}
