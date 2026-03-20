"use client";

import useSWR from "swr";
import { useSession } from "next-auth/react";
import { apiFetch } from "@/lib/api";
import { Task } from "@/types/task";

export function useTasks(gtdType?: string) {
  const { data: session } = useSession();
  const token = session?.backendToken;

  const key = token ? `/api/tasks${gtdType ? `?gtd_type=${gtdType}` : ""}` : null;

  const { data, error, isLoading, mutate } = useSWR<Task[]>(
    key,
    (url: string) => apiFetch(url, { token }),
    {
      refreshInterval: 30000,
      revalidateOnFocus: true,
    },
  );

  return {
    tasks: data || [],
    error,
    isLoading,
    mutate,
  };
}
