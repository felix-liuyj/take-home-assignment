import { downloadUrl } from "../api";
import { DownloadIcon, FileIcon, RefreshIcon } from "../icons";
import type { JobStatusResponse } from "../types";
import { StatusStep, formatTime, statusLabel } from "../utils/jobStatus";

interface StatusPanelProps {
  job: JobStatusResponse | null;
  onRefresh: () => void;
  statusSteps: StatusStep[];
}

export function StatusPanel({ job, onRefresh, statusSteps }: StatusPanelProps): JSX.Element {
  return (
    <aside className={`status-panel${job ? ` status-${job.status}` : ""}`}>
      <PanelHeading />
      {job ? <JobDetails job={job} onRefresh={onRefresh} statusSteps={statusSteps} /> : <EmptyState />}
    </aside>
  );
}

function PanelHeading(): JSX.Element {
  return (
    <div className="panel-heading">
      <FileIcon />
      <h2>任务状态</h2>
    </div>
  );
}

function JobDetails(props: StatusPanelProps & { job: JobStatusResponse }): JSX.Element {
  return (
    <>
      <StatusSummary job={props.job} onRefresh={props.onRefresh} />
      <JobMeta job={props.job} />
      <StatusTimeline steps={props.statusSteps} />
      {props.job.errorMessage ? <p className="error-text">{props.job.errorMessage}</p> : null}
      {props.job.downloadUrl ? <DownloadLink url={props.job.downloadUrl} /> : null}
    </>
  );
}

function StatusSummary(props: { job: JobStatusResponse; onRefresh: () => void }): JSX.Element {
  return (
    <div className="status-summary">
      <div>
        <span className={`status-dot ${props.job.status}`} />
        <span>
          <strong>{statusLabel[props.job.status]}</strong>
          <small>{statusHint(props.job)}</small>
        </span>
      </div>
      <button className="icon-button" onClick={props.onRefresh} type="button">
        <RefreshIcon />
        刷新
      </button>
    </div>
  );
}

function JobMeta({ job }: { job: JobStatusResponse }): JSX.Element {
  return (
    <dl className="job-meta">
      <MetaItem label="任务 ID" value={job.jobId} />
      <MetaItem label="创建时间" value={formatTime(job.createdAt)} />
      <MetaItem label="开始时间" value={formatTime(job.startedAt)} />
      <MetaItem label="完成时间" value={formatTime(job.completedAt)} />
    </dl>
  );
}

function MetaItem(props: { label: string; value: string }): JSX.Element {
  return (
    <div>
      <dt>{props.label}</dt>
      <dd>{props.value}</dd>
    </div>
  );
}

function StatusTimeline({ steps }: { steps: StatusStep[] }): JSX.Element {
  return (
    <ol className="timeline">
      {steps.map((step) => (
        <li className={step.state} key={step.label}>
          <span className="timeline-marker" />
          <span className="timeline-label">{step.label}</span>
        </li>
      ))}
    </ol>
  );
}

function DownloadLink({ url }: { url: string }): JSX.Element {
  return (
    <a className="download-button" href={downloadUrl(url)}>
      <DownloadIcon />
      下载 Word 报告
    </a>
  );
}

function EmptyState(): JSX.Element {
  return (
    <div className="empty-state">
      <FileIcon />
      <p>提交模板和 CSV 后，任务进度会显示在这里。</p>
    </div>
  );
}

function statusHint(job: JobStatusResponse): string {
  if (job.status === "queued") {
    return "任务已进入后台队列";
  }
  if (job.status === "running") {
    return "正在计算指标并生成报告";
  }
  if (job.status === "failed") {
    return "请查看失败原因后重新提交";
  }
  return "报告已生成，可直接下载";
}
