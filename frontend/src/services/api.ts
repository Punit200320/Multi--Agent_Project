import axios from "axios";
import type {
  AgentDTO,
  AgentRunDTO,
  AnalyticsDTO,
  DocumentDTO,
  HumanReviewDTO,
  PaginatedResponse,
  TicketDTO,
  TokenResponse,
  UserDTO,
} from "../types/api";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "";

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 180000,
});

apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem("agentflow_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export const authApi = {
  register: async (payload: {
    email: string;
    full_name: string;
    password: string;
    role?: string;
  }): Promise<TokenResponse> => {
    const { data } = await apiClient.post<TokenResponse>("/api/auth/register", payload);
    return data;
  },
  login: async (payload: { email: string; password: string }): Promise<TokenResponse> => {
    const { data } = await apiClient.post<TokenResponse>("/api/auth/login", payload);
    return data;
  },
  me: async (): Promise<UserDTO> => {
    const { data } = await apiClient.get<UserDTO>("/api/auth/me");
    return data;
  },
};

export const ticketsApi = {
  list: async (page = 1, size = 20): Promise<PaginatedResponse<TicketDTO>> => {
    const { data } = await apiClient.get<PaginatedResponse<TicketDTO>>("/api/tickets", {
      params: { page, size },
    });
    return data;
  },
  get: async (id: string): Promise<TicketDTO> => {
    const { data } = await apiClient.get<TicketDTO>(`/api/tickets/${id}`);
    return data;
  },
  create: async (payload: {
    subject: string;
    description: string;
    priority: string;
  }): Promise<TicketDTO> => {
    const { data } = await apiClient.post<TicketDTO>("/api/tickets", payload);
    return data;
  },
  process: async (id: string): Promise<AgentRunDTO> => {
    const { data } = await apiClient.post<AgentRunDTO>(`/api/tickets/${id}/process`);
    return data;
  },
};

export const workflowsApi = {
  listRuns: async (): Promise<AgentRunDTO[]> => (await apiClient.get("/api/runs")).data,
  listAgents: async (): Promise<AgentDTO[]> => {
    const { data } = await apiClient.get<AgentDTO[]>("/api/agents");
    return data;
  },
  getRun: async (id: string): Promise<AgentRunDTO> => {
    const { data } = await apiClient.get<AgentRunDTO>(`/api/runs/${id}`);
    return data;
  },
  getRunLogs: async (id: string): Promise<{ run_id: string; events: unknown[]; errors: string[] }> => {
    const { data } = await apiClient.get(`/api/runs/${id}/logs`);
    return data;
  },
  resumeRun: async (
    id: string,
    payload: { approved: boolean; final_response?: string; decision_notes?: string }
  ): Promise<AgentRunDTO> => {
    const { data } = await apiClient.post<AgentRunDTO>(`/api/runs/${id}/resume`, payload);
    return data;
  },
  listReviews: async (page = 1, size = 20): Promise<PaginatedResponse<HumanReviewDTO>> => {
    const { data } = await apiClient.get<PaginatedResponse<HumanReviewDTO>>("/api/reviews", {
      params: { page, size },
    });
    return data;
  },
};

export const documentsApi = {
  list: async (page = 1, size = 20): Promise<PaginatedResponse<DocumentDTO>> => {
    const { data } = await apiClient.get<PaginatedResponse<DocumentDTO>>("/api/documents", {
      params: { page, size },
    });
    return data;
  },
  upload: async (file: File, title: string): Promise<DocumentDTO> => {
    const form = new FormData();
    form.append("file", file);
    form.append("title", title);
    const { data } = await apiClient.post<DocumentDTO>("/api/documents", form);
    return data;
  },
  remove: async (id: string): Promise<void> => {
    await apiClient.delete(`/api/documents/${id}`);
  },
  search: async (query: string, topK = 5) => {
    const { data } = await apiClient.get("/api/documents/search", {
      params: { query, top_k: topK },
    });
    return data as Array<{ document_id: string; title: string; snippet: string; score: number }>;
  },
};

export const systemApi = {
  config: async (): Promise<{mode:string; gemini:string; groq:string; gemini_configured:boolean; groq_configured:boolean; queue:string; checkpoint:string; checkpoint_warning:string; ready:boolean}> => (await apiClient.get("/api/system/config")).data,
  analytics: async (): Promise<AnalyticsDTO> => {
    const { data } = await apiClient.get<AnalyticsDTO>("/api/analytics");
    return data;
  },
  health: async (): Promise<{ status: string }> => {
    const { data } = await apiClient.get<{ status: string }>("/health");
    return data;
  },
};
