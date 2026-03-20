"use client";

import { useCallback, useRef } from "react";
import { useSession } from "next-auth/react";
import { useChatStore } from "@/stores/chatStore";
import { streamChat } from "@/lib/sse";

export function useChat() {
  const { data: session } = useSession();
  const abortRef = useRef<AbortController | null>(null);
  const {
    activeSessionId,
    isStreaming,
    setStreaming,
    handleSSEEvent,
    setActiveSession,
    classifiedItems,
    pendingItems,
  } = useChatStore();

  const sendMessage = useCallback(
    async (content: string) => {
      if (!session?.backendToken || isStreaming) return;

      const controller = new AbortController();
      abortRef.current = controller;
      setStreaming(true);

      try {
        await streamChat(
          content,
          activeSessionId,
          session.backendToken,
          (event) => {
            handleSSEEvent(event);
            if (event.event === "done" && event.data.session_id) {
              setActiveSession(event.data.session_id as string);
            }
          },
          controller.signal,
        );
      } catch (err) {
        if ((err as Error).name !== "AbortError") {
          console.error("Chat error:", err);
        }
      } finally {
        setStreaming(false);
      }
    },
    [session, activeSessionId, isStreaming, setStreaming, handleSSEEvent, setActiveSession],
  );

  const cancel = useCallback(() => {
    abortRef.current?.abort();
  }, []);

  return {
    sendMessage,
    cancel,
    isStreaming,
    classifiedItems,
    pendingItems,
    activeSessionId,
  };
}
