import type {
  BootstrapResponse,
  DelayPredictionResponse,
  HeatmapResponse,
  PipelineResponse,
  RecommendResponse,
} from "./types";

async function apiFetch<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
  });
  if (!res.ok) {
    const text = await res.text().catch(() => "");
    throw new Error(`API ${res.status}: ${text || res.statusText}`);
  }
  return res.json() as Promise<T>;
}

export function fetchBootstrap(): Promise<BootstrapResponse> {
  return apiFetch<BootstrapResponse>("/api/py/bootstrap");
}

export interface RecommendPayload {
  weekly_budget_aud: number;
  annual_salary_aud?: number | null;
  workplace_id: string;
  bedrooms: number;
  departure_hour: number;
  weather_scenario: "clear" | "rain" | "heavy_rain" | "storm";
  weight_budget: number;
  weight_commute: number;
  weight_reliability: number;
  weight_liveability: number;
}

export function fetchRecommendations(payload: RecommendPayload): Promise<RecommendResponse> {
  return apiFetch<RecommendResponse>("/api/py/recommend", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export interface DelayPredictPayload {
  line_code: string;
  hour_of_day: number;
  day_of_week: number;
  is_public_holiday: boolean;
  rainfall_mm: number;
  wind_kmh: number;
  temp_c: number;
  recent_incidents: number;
}

export function fetchDelayPrediction(payload: DelayPredictPayload): Promise<DelayPredictionResponse> {
  return apiFetch<DelayPredictionResponse>("/api/py/predict-delay", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function fetchHeatmap(dayType: "weekday" | "weekend"): Promise<HeatmapResponse> {
  return apiFetch<HeatmapResponse>(`/api/py/analytics/heatmap?day_type=${dayType}`);
}

export function fetchPipelineStatus(): Promise<PipelineResponse> {
  return apiFetch<PipelineResponse>("/api/py/pipeline");
}

export function fetchLiveStream(persist = false): Promise<import("./types").LiveStreamResponse> {
  return apiFetch<import("./types").LiveStreamResponse>(
    `/api/py/stream/live?persist=${persist ? "true" : "false"}`
  );
}

export function triggerStreamPulse(): Promise<import("./types").LiveStreamResponse> {
  return apiFetch<import("./types").LiveStreamResponse>("/api/py/stream/pulse", {
    method: "POST",
  });
}
