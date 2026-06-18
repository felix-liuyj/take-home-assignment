import { FormEvent, useEffect, useMemo, useState } from "react";

import { fetchJob, submitJob } from "../api";
import type { JobStatusResponse } from "../types";
import { buildStatusSteps, isActiveJob } from "../utils/jobStatus";

export function useReportJob() {
  const [templateFile, setTemplateFile] = useState<File | null>(null);
  const [dataFile, setDataFile] = useState<File | null>(null);
  const [instructions, setInstructions] = useState("");
  const [job, setJob] = useState<JobStatusResponse | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [errorMessage, setErrorMessage] = useState("");
  const statusSteps = useMemo(() => buildStatusSteps(job), [job]);

  useJobPolling(job, setJob, setErrorMessage);

  return {
    dataFile,
    errorMessage,
    instructions,
    isSubmitting,
    job,
    setDataFile,
    setInstructions,
    setTemplateFile,
    statusSteps,
    templateFile,
    canSubmit: Boolean(templateFile && dataFile && !isSubmitting),
    handleSubmit: createSubmitHandler({
      dataFile,
      instructions,
      setErrorMessage,
      setIsSubmitting,
      setJob,
      templateFile
    }),
    refreshStatus: createRefreshHandler(job, setJob, setErrorMessage)
  };
}

function useJobPolling(
  job: JobStatusResponse | null,
  setJob: (job: JobStatusResponse) => void,
  setErrorMessage: (message: string) => void
): void {
  useEffect(() => {
    if (!isActiveJob(job)) {
      return undefined;
    }
    const timer = window.setInterval(() => {
      fetchJob(job.jobId).then(setJob).catch((error: Error) => setErrorMessage(error.message));
    }, 1800);
    return () => window.clearInterval(timer);
  }, [job, setErrorMessage, setJob]);
}

interface SubmitHandlerOptions {
  dataFile: File | null;
  instructions: string;
  setErrorMessage: (message: string) => void;
  setIsSubmitting: (isSubmitting: boolean) => void;
  setJob: (job: JobStatusResponse) => void;
  templateFile: File | null;
}

function createSubmitHandler(options: SubmitHandlerOptions) {
  return async (event: FormEvent<HTMLFormElement>): Promise<void> => {
    event.preventDefault();
    if (!options.templateFile || !options.dataFile) {
      return;
    }
    await submitFiles(options);
  };
}

async function submitFiles(options: SubmitHandlerOptions): Promise<void> {
  options.setIsSubmitting(true);
  options.setErrorMessage("");
  try {
    const created = await submitJob(buildFormData(options));
    options.setJob(await fetchJob(created.jobId));
  } catch (error) {
    options.setErrorMessage(error instanceof Error ? error.message : "提交失败");
  } finally {
    options.setIsSubmitting(false);
  }
}

function buildFormData(options: SubmitHandlerOptions): FormData {
  const formData = new FormData();
  formData.append("template", options.templateFile as File);
  formData.append("data", options.dataFile as File);
  if (options.instructions.trim()) {
    formData.append("instructions", options.instructions.trim());
  }
  return formData;
}

function createRefreshHandler(
  job: JobStatusResponse | null,
  setJob: (job: JobStatusResponse) => void,
  setErrorMessage: (message: string) => void
) {
  return async (): Promise<void> => {
    if (!job) {
      return;
    }
    setErrorMessage("");
    try {
      setJob(await fetchJob(job.jobId));
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : "刷新失败");
    }
  };
}
