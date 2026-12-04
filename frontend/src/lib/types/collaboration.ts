export type TaskStatus = "todo" | "in_progress" | "review" | "done";

export interface Task {
  id: string;
  project_id: string;
  title: string;
  description: string | null;
  status: TaskStatus;
  assignee_id: string | null;
  assignee_name: string | null;
  due_date: string | null;
  position: number;
  wbs_code?: string | null;
  duration_days?: number;
  optimistic_days?: number | null;
  most_likely_days?: number | null;
  pessimistic_days?: number | null;
  raci_responsible?: string | null;
  raci_accountable?: string | null;
  raci_consulted?: string | null;
  raci_informed?: string | null;
  phase_gate?: string;
  budget_allocation?: number;
  created_at: string;
  updated_at: string;
}

export interface PipScheduleItem {
  id: string;
  wbs_code: string;
  title: string;
  status: TaskStatus;
  phase_gate: string;
  budget_allocation: number;
  expected_days: number;
  std_dev_days: number;
  is_pert: boolean;
  optimistic_days: number | null;
  most_likely_days: number | null;
  pessimistic_days: number | null;
  raci_responsible: string | null;
  raci_accountable: string | null;
  raci_consulted: string | null;
  raci_informed: string | null;
  early_start: number;
  early_finish: number;
  late_start: number;
  late_finish: number;
  slack_days: number;
  is_critical: boolean;
}

export interface PipScheduleResponse {
  project_id: string;
  currency?: string;
  total_tasks: number;
  completed_tasks: number;
  progress_pct: number;
  project_duration_days: number;
  project_duration_months: number;
  critical_path_std_dev_days: number;
  p90_duration_days: number;
  peak_parallel_tasks: number;
  total_pip_budget: number;
  pip_maturity: string;
  pip_maturity_label: string;
  critical_path_task_ids: string[];
  critical_path_titles: string[];
  items: PipScheduleItem[];
  raci_matrix: Array<{
    task_id: string;
    wbs_code: string;
    title: string;
    responsible: string;
    accountable: string;
    consulted: string;
    informed: string;
    is_critical: boolean;
  }>;
}

export interface TaskDependency {
  id: string;
  project_id: string;
  predecessor_task_id: string;
  successor_task_id: string;
  created_at: string;
}

export interface GroupedTasks {
  todo: Task[];
  in_progress: Task[];
  review: Task[];
  done: Task[];
}

export interface ChatMessage {
  id: string;
  project_id: string;
  user_id: string;
  user_name: string;
  content: string;
  created_at: string;
}

export interface ChatMessagesResponse {
  items: ChatMessage[];
  total: number;
}
