export type JobStatus = "queued" | "running" | "completed" | "failed";

export interface JobStatusResponse {
  jobId: string;
  status: JobStatus;
  createdAt: string;
  startedAt: string | null;
  completedAt: string | null;
  errorMessage: string | null;
  downloadUrl: string | null;
}

export interface JobCreateResponse {
  jobId: string;
  status: JobStatus;
}

export interface HealthResponse {
  status: string;
}
