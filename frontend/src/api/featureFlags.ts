import { apiFetch } from "./client";

interface FeatureFlags {
  notifications: boolean;
  telegram: boolean;
  confirmations: boolean;
  telegram_communications: boolean;
}

export function fetchFeatureFlags(): Promise<FeatureFlags> {
  return apiFetch<FeatureFlags>("/feature-flags");
}
