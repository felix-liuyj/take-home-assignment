import { useEffect, useState } from "react";

import { fetchHealth } from "../api";

const HEALTH_POLLING_MS = 5000;

export type ServiceHealthStatus = "checking" | "online" | "offline";

export interface ServiceHealth {
  checkedAt: string | null;
  status: ServiceHealthStatus;
}

export function useServiceHealth(): ServiceHealth {
  const [health, setHealth] = useState<ServiceHealth>({ checkedAt: null, status: "checking" });

  useEffect(() => {
    let mounted = true;
    const pollHealth = async (): Promise<void> => {
      const nextHealth = await readHealth();
      if (mounted) {
        setHealth(nextHealth);
      }
    };
    void pollHealth();
    const timer = window.setInterval(() => void pollHealth(), HEALTH_POLLING_MS);
    return () => {
      mounted = false;
      window.clearInterval(timer);
    };
  }, []);

  return health;
}

async function readHealth(): Promise<ServiceHealth> {
  try {
    const response = await fetchHealth();
    return { checkedAt: new Date().toISOString(), status: response.status === "ok" ? "online" : "offline" };
  } catch {
    return { checkedAt: new Date().toISOString(), status: "offline" };
  }
}
