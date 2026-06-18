import { useServiceHealth } from "../hooks/useServiceHealth";

const healthLabel = {
  checking: "连接中",
  online: "连接正常",
  offline: "连接失败"
};

export function AppHeader(): JSX.Element {
  const health = useServiceHealth();

  return (
    <header className="topbar">
      <div>
        <p className="section-label">Take-Home Assignment</p>
        <h1>停车明细分析报告生成</h1>
      </div>
      <div aria-live="polite" className={`health-status health-status-${health.status}`} role="status">
        <span className="health-status-dot" />
        <span>服务状态：{healthLabel[health.status]}</span>
      </div>
    </header>
  );
}
