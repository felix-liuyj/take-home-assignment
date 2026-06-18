import type { JobStatusResponse } from "../types";

export type StepState = "complete" | "current" | "failed" | "pending";

export interface StatusStep {
  label: string;
  state: StepState;
}

export const statusLabel: Record<string, string> = {
  queued: "排队中",
  running: "生成中",
  completed: "已完成",
  failed: "失败"
};

export function isActiveJob(job: JobStatusResponse | null): job is JobStatusResponse {
  return job?.status === "queued" || job?.status === "running";
}

export function buildStatusSteps(job: JobStatusResponse | null): StatusStep[] {
  const steps = baseSteps();
  if (!job) {
    return steps.map((step) => ({ ...step, state: "pending" }));
  }
  return steps.map((step, index) => {
    const state = stepState(job, index);
    return { ...step, state };
  });
}

export function formatTime(value: string | null): string {
  if (!value) {
    return "未记录";
  }
  return new Intl.DateTimeFormat("zh-CN", {
    dateStyle: "short",
    timeStyle: "medium"
  }).format(new Date(value));
}

function activeStepIndex(job: JobStatusResponse): number {
  if (job.status === "completed") {
    return 2;
  }
  if (job.status === "running" || (job.status === "failed" && job.startedAt)) {
    return 1;
  }
  return 0;
}

function baseSteps(): Array<Omit<StatusStep, "state">> {
  return [{ label: "已提交" }, { label: "生成中" }, { label: "可下载" }];
}

function stepState(job: JobStatusResponse, index: number): StepState {
  if (job.status === "failed" && index === Math.min(activeStepIndex(job), 1)) {
    return "failed";
  }
  if (index < activeStepIndex(job)) {
    return "complete";
  }
  if (index === activeStepIndex(job)) {
    return job.status === "completed" ? "complete" : "current";
  }
  return "pending";
}
