"use client";

import Link from "next/link";
import { useSession, signOut } from "next-auth/react";

export function Navbar() {
  const { data: session } = useSession();

  return (
    <nav className="flex items-center justify-between px-4 py-2 border-b border-gray-200 bg-white">
      <div className="flex items-center gap-2">
        <h1 className="text-sm font-bold text-gray-900">BrainDump</h1>
      </div>
      <div className="flex items-center gap-3">
        {session?.user?.name && (
          <span className="text-xs text-gray-500">{session.user.name}</span>
        )}
        <Link
          href="/setup"
          className="text-xs text-gray-500 hover:text-gray-700"
        >
          Integrations
        </Link>
        <button
          onClick={() => signOut({ callbackUrl: "/login" })}
          className="text-xs text-gray-500 hover:text-gray-700"
        >
          Sign out
        </button>
      </div>
    </nav>
  );
}
