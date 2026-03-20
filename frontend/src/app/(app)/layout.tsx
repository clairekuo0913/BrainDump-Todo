import { redirect } from "next/navigation";
import { auth } from "@/lib/auth";
import { AppShell } from "@/components/layout";
import { Navbar } from "@/components/layout";

export default async function AppShellLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const session = await auth();

  if (!session) {
    redirect("/login");
  }

  if (!session.hasNotion) {
    redirect("/setup");
  }

  return (
    <div className="flex min-h-screen flex-col">
      <Navbar />
      <AppShell>{children}</AppShell>
    </div>
  );
}
