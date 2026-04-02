export interface Task {
  id: string;
  flow_id: string;
  current_state_id: string;
  title: string;
  description: string | null;
  assigned_to: string | null;
  created_by: string;
  priority: "low" | "medium" | "high" | "urgent";
  due_date: string | null;
  metadata: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

export interface TaskHistory {
  id: string;
  task_id: string;
  from_state_id: string | null;
  to_state_id: string | null;
  changed_by: string;
  assigned_to: string | null;
  comment: string | null;
  timestamp: string;
}
