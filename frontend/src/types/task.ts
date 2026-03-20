export type GTDType = "project" | "next_action" | "waiting_for" | "someday_maybe" | "reference" | "calendar";

export type TaskStatus = "not_started" | "in_progress" | "done" | "waiting";

export interface Task {
  id: string;
  title: string;
  gtdType: GTDType;
  status: TaskStatus;
  dueDate?: string;
  project?: string;
  context?: string;
  notes?: string;
  notionPageId?: string;
  notionSyncedAt?: string;
}

export interface CalendarEvent {
  id: string;
  title: string;
  start: string;
  end: string;
  allDay: boolean;
}
