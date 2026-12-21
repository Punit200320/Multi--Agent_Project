export type WorkflowStatus =
  | "QUEUED"
  | "RUNNING"
  | "AWAITING_REVIEW"
  | "COMPLETED"
  | "REJECTED"
  | "FAILED";

export interface UserDTO {
  id: string;
  email: string;
  full_name: string;
  role: "customer" | "support_agent" | "admin";
  is_active: boolean;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  user: UserDTO;
}

export interface TicketDTO {
  id: string;
  customer_id: string;
  subject: string;
  description: string;
  status: WorkflowStatus;
  priority: "low" | "normal" | "high" | "urgent";
  created_at: string;
  updated_at: string;
}

export interface AgentDTO {
  id: string;
  name: string;
  role: string;
  model_provider: string;
  model_name: string;
  is_active: boolean;
}

export interface ExecutionEventDTO {
  event_id?: string;
  workflow_id?: string;
  timestamp: string;
  agent: string;
  event_type: string;
  message: string;
}

export interface CitationDTO {
  document_id: string;
  title: string;
  chunk_index: number;
  snippet: string;
  score: number;
}

export interface AgentRunDTO {
  id: string;
  ticket_id: string;
  thread_id: string;
  status: WorkflowStatus;
  final_response: string | null;
  citations_json: CitationDTO[];
  events_json: ExecutionEventDTO[];
  errors_json: string[];
  created_at: string;
  updated_at: string;
}

export interface HumanReviewDTO {
  id: string;
  run_id: string;
  reason: string;
  status: string;
  reviewer_id: string | null;
  decision_notes: string | null;
  created_at: string;
}

export interface DocumentDTO {
  id: string;
  owner_id: string;
  title: string;
  source_type: "pdf" | "txt";
  ai_document_id: string;
  created_at: string;
}

export interface AnalyticsDTO {
  total_tickets: number;
  total_runs: number;
  completed_runs: number;
  awaiting_review_runs: number;
  failed_runs: number;
  total_tokens_used: number;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  size: number;
}
