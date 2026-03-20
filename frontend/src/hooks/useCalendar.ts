"use client";

import useSWR from "swr";
import { useSession } from "next-auth/react";
import { apiFetch } from "@/lib/api";
import { CalendarEvent } from "@/types/task";

export function useCalendar(range: "today" | "week" = "today") {
  const { data: session } = useSession();
  const token = session?.backendToken;

  const key = token ? `/api/calendar/${range}` : null;

  const { data, error, isLoading } = useSWR<CalendarEvent[]>(
    key,
    (url: string) => apiFetch(url, { token }),
    { refreshInterval: 60000 },
  );

  return {
    events: data || [],
    error,
    isLoading,
  };
}
