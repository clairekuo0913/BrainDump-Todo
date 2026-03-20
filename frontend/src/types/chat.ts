export type MessageRole = "user" | "assistant" | "system";

export interface Message {
  id: string;
  role: MessageRole;
  content: string;
  metadata?: Record<string, unknown>;
  createdAt: Date;
}

export interface ChatSession {
  id: string;
  title: string | null;
  messages: Message[];
  createdAt: Date;
}

export type SSEEventType = "thinking" | "question" | "classified" | "synced" | "error" | "token" | "done";

export interface SSEEvent {
  event: SSEEventType;
  data: Record<string, unknown>;
}

export interface ParsedItem {
  id: number;
  raw: string;
  title: string;
  isActionable: boolean;
  status: "needs_clarify" | "classified" | "synced";
}

export interface ClassifiedItem {
  id: number;
  title: string;
  gtdType: GTDType;
  status: string;
  dueDate?: string;
  project?: string;
  context?: string;
  notes?: string;
}

export type GTDType = "project" | "next_action" | "waiting_for" | "someday_maybe" | "reference" | "calendar";
