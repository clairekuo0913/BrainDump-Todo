import { create } from "zustand";
import { Message, ChatSession, ParsedItem, ClassifiedItem, SSEEvent } from "@/types/chat";

interface ChatStore {
  sessions: Map<string, ChatSession>;
  activeSessionId: string | null;
  isStreaming: boolean;
  pendingItems: ParsedItem[];
  classifiedItems: ClassifiedItem[];

  setActiveSession: (id: string) => void;
  addMessage: (sessionId: string, message: Message) => void;
  setStreaming: (streaming: boolean) => void;
  handleSSEEvent: (event: SSEEvent) => void;
  setPendingItems: (items: ParsedItem[]) => void;
  updateClassifiedItem: (itemId: number, changes: Partial<ClassifiedItem>) => void;
  markItemSynced: (itemId: number) => void;
  reset: () => void;
}

export const useChatStore = create<ChatStore>((set) => ({
  sessions: new Map(),
  activeSessionId: null,
  isStreaming: false,
  pendingItems: [],
  classifiedItems: [],

  setActiveSession: (id) => set({ activeSessionId: id }),

  addMessage: (sessionId, message) =>
    set((state) => {
      const sessions = new Map(state.sessions);
      const session = sessions.get(sessionId);
      if (session) {
        session.messages = [...session.messages, message];
      } else {
        sessions.set(sessionId, {
          id: sessionId,
          title: null,
          messages: [message],
          createdAt: new Date(),
        });
      }
      return { sessions };
    }),

  setStreaming: (streaming) => set({ isStreaming: streaming }),

  handleSSEEvent: (event) => {
    const { data } = event;
    switch (event.event) {
      case "thinking":
        set({ isStreaming: true });
        break;
      case "question":
        // Append question as assistant message
        break;
      case "classified": {
        const raw = data as Record<string, unknown>;
        const item: ClassifiedItem = {
          id: raw.id as number,
          title: raw.title as string,
          gtdType: (raw.gtd_type || raw.gtdType) as ClassifiedItem["gtdType"],
          status: (raw.status as string) || "not_started",
          dueDate: (raw.due_date || raw.dueDate) as string | undefined,
          project: raw.project as string | undefined,
          context: raw.context as string | undefined,
          notes: raw.notes as string | undefined,
        };
        set((state) => ({
          classifiedItems: [...state.classifiedItems, item],
          pendingItems: state.pendingItems.filter((p) => p.id !== item.id),
        }));
        break;
      }
      case "synced": {
        const itemId = data.item_id as number;
        set((state) => ({
          classifiedItems: state.classifiedItems.map((item) =>
            item.id === itemId ? { ...item, status: "synced" } : item
          ),
        }));
        break;
      }
      case "error":
        set({ isStreaming: false });
        break;
    }
  },

  setPendingItems: (items) => set({ pendingItems: items }),

  updateClassifiedItem: (itemId, changes) =>
    set((state) => ({
      classifiedItems: state.classifiedItems.map((item) =>
        item.id === itemId ? { ...item, ...changes } : item
      ),
    })),

  markItemSynced: (itemId) =>
    set((state) => ({
      classifiedItems: state.classifiedItems.map((item) =>
        item.id === itemId ? { ...item, status: "synced" } : item
      ),
    })),

  reset: () =>
    set({
      sessions: new Map(),
      activeSessionId: null,
      isStreaming: false,
      pendingItems: [],
      classifiedItems: [],
    }),
}));
