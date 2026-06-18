import type { HealthResponse, JobCreateResponse, JobStatusResponse } from "./types";

const API_BASE_URL = normalizeBaseUrl(import.meta.env.VITE_API_BASE_URL || "http://localhost:8000");

export function apiUrl(path: string): string {
  if (path.startsWith("http")) {
    return path;
  }
  return `${API_BASE_URL}/${path.replace(/^\/+/, "")}`;
}

export function downloadUrl(path: string): string {
  return apiUrl(path);
}

export async function submitJob(formData: FormData): Promise<JobCreateResponse> {
  const response = await fetch(apiUrl("/jobs"), {
    method: "POST",
    body: formData
  });
  if (!response.ok) {
    throw new Error(await readError(response));
  }
  return response.json();
}

export async function fetchJob(jobId: string): Promise<JobStatusResponse> {
  const response = await fetch(apiUrl(`/jobs/${jobId}`));
  if (!response.ok) {
    throw new Error(await readError(response));
  }
  return response.json();
}

export async function fetchHealth(): Promise<HealthResponse> {
  const response = await fetch(apiUrl("/health"), { cache: "no-store" });
  if (!response.ok) {
    throw new Error(await readError(response));
  }
  return response.json();
}

async function readError(response: Response): Promise<string> {
  try {
    const data = await response.json();
    return data.detail || response.statusText;
  } catch {
    return response.statusText;
  }
}

function normalizeBaseUrl(value: string): string {
  return value.replace(/\/+$/, "");
}
