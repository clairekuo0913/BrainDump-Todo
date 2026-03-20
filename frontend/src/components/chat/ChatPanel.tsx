"use client";

import { useEffect, useRef, useState, useCallback } from "react";
import { useSession } from "next-auth/react";
import { MessageBubble } from "./MessageBubble";
import { ThinkingIndicator } from "./ThinkingIndicator";
import { ClarifyCard } from "./ClarifyCard";
import { ClassifiedCard } from "./ClassifiedCard";
import { ChatInput } from "./ChatInput";
import { useChatStore } from "@/stores/chatStore";
import { streamChat } from "@/lib/sse";
import { apiFetch } from "@/lib/api";
import { Toast } from "@/components/ui/Toast";
import { Message, ClassifiedItem } from "@/types/chat";

interface ChatEvent {
  event: string;
  data: Record<string, unknown>;
  id?: number;
  text?: string;
  isClear?: boolean;
}

export function ChatPanel() {
  const { data: session } = useSession();
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const abortRef = useRef<AbortController | null>(null);

  const {
    activeSessionId,
    setActiveSession,
    addMessage,
    isStreaming,
    setStreaming,
    classifiedItems,
    handleSSEEvent,
  } = useChatStore();

  const [messages, setMessages] = useState<Message[]>([]);
  const [thinkingStage, setThinkingStage] = useState<string | null>(null);
  const [chatEvents, setChatEvents] = useState<ChatEvent[]>([]);
  const [toast, setToast] = useState<{ message: string; type: "error" | "success" } | null>(null);

  const scrollToBottom = useCallback(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, []);

  useEffect(() => {
    scrollToBottom();
  }, [messages, chatEvents, isStreaming, scrollToBottom]);

  const handleSend = async (content: string) => {
    if (!session?.backendToken) {
      console.error("No backend token — try signing out and back in");
      setToast({ message: "Not authenticated. Please sign out and sign in again.", type: "error" });
      return;
    }

    const userMsg: Message = {
      id: crypto.randomUUID(),
      role: "user",
      content,
      createdAt: new Date(),
    };
    setMessages((prev) => [...prev, userMsg]);
    setStreaming(true);
    setThinkingStage(null);
    setChatEvents([]);

    const controller = new AbortController();
    abortRef.current = controller;

    try {
      await streamChat(
        content,
        activeSessionId,
        session.backendToken,
        (event) => {
          handleSSEEvent(event);

          switch (event.event) {
            case "thinking":
              setThinkingStage(event.data.stage as string);
              break;
            case "token":
              // Real-time token streaming for clarify questions
              break;
            case "question":
              setThinkingStage(null);
              setChatEvents((prev) => [
                ...prev,
                {
                  event: "question",
                  data: event.data,
                  id: event.data.item_id as number,
                  text: event.data.text as string,
                  isClear: event.data.is_clear as boolean,
                },
              ]);
              break;
            case "classified":
              setThinkingStage(null);
              break;
            case "error":
              setThinkingStage(null);
              setToast({ message: (event.data.message as string) || "Something went wrong", type: "error" });
              break;
          }

          if (event.event === "done" && event.data.session_id) {
            setActiveSession(event.data.session_id as string);
          }
        },
        controller.signal,
      );
    } catch (err) {
      if ((err as Error).name !== "AbortError") {
        console.error("Chat error:", err);
        setToast({ message: "Connection lost. Please try again.", type: "error" });
      }
    } finally {
      setStreaming(false);
      setThinkingStage(null);
    }
  };

  const handleConfirm = async (itemId: number) => {
    if (!session?.backendToken) return;
    const item = classifiedItems.find((i) => i.id === itemId);
    if (!item) return;

    try {
      await apiFetch("/api/tasks", {
        method: "POST",
        token: session.backendToken,
        body: JSON.stringify({
          title: item.title,
          gtd_type: item.gtdType,
          status: item.status || "not_started",
          due_date: item.dueDate || null,
          project: item.project || null,
          context: item.context || null,
          notes: item.notes || null,
        }),
      });
      useChatStore.getState().markItemSynced(itemId);
      setToast({ message: "Task saved!", type: "success" });
    } catch (err) {
      console.error("Save error:", err);
      setToast({ message: "Failed to save task", type: "error" });
    }
  };

  return (
    <div className="flex flex-col h-full bg-white">
      <div className="px-4 py-3 border-b border-gray-200">
        <h2 className="text-sm font-semibold text-gray-700">Chat</h2>
      </div>

      <div className="flex-1 overflow-y-auto px-4 py-4">
        {messages.length === 0 && (
          <div className="flex flex-col items-center justify-center h-full text-gray-400">
            <p className="text-lg font-medium">Brain dump your tasks</p>
            <p className="text-sm mt-1">Type anything — I&apos;ll help you organize it GTD-style</p>
          </div>
        )}

        {messages.map((msg) => (
          <MessageBubble key={msg.id} role={msg.role as "user" | "assistant"} content={msg.content} />
        ))}

        {chatEvents.map((evt, i) => {
          if (evt.event === "question") {
            return <ClarifyCard key={i} itemId={evt.id!} text={evt.text!} isClear={evt.isClear!} />;
          }
          return null;
        })}

        {classifiedItems.map((item) => (
          <ClassifiedCard
            key={item.id}
            item={item}
            onConfirm={handleConfirm}
          />
        ))}

        {thinkingStage && <ThinkingIndicator stage={thinkingStage} />}

        <div ref={messagesEndRef} />
      </div>

      <ChatInput onSend={handleSend} disabled={isStreaming} />

      {toast && (
        <Toast
          message={toast.message}
          type={toast.type}
          onClose={() => setToast(null)}
        />
      )}
    </div>
  );
}
