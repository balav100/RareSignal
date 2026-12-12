export const modelNames = ['Isolation Forest', 'One-Class SVM', 'Random Forest', 'Autoencoder'] as const;
export type Model = typeof modelNames[number];
export type Metrics = {tp: number; fp: number; fn: number; tn: number; precision: number; recall: number; f1: number; cost: number};
export type ModelReport = {
  average_precision: number; ap_interval: [number,number]; cost_percentile: number; f1_percentile: number;
  default: Metrics; operating_points: (Metrics & {percentile: number; threshold: number})[];
  curve: {precision: number; recall: number}[];
};
export type Benchmark = Record<Model,ModelReport> & {
  population: {fit: number; validation: number; test: number; positive: number; baseline_ap: number; features: number;
    miss_cost: number; false_alert_cost: number};
};
export type Row = {score: number; flagged: boolean; missing: number; deviations: {sensor: string; reading: number; scaled_deviation: number}[]};
export type UploadResult = {model: Model; percentile: number; results: Row[]};
export const int = new Intl.NumberFormat('en');
export const pc = new Intl.NumberFormat('en', {style:'percent', maximumFractionDigits:1});

export async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch('/api/' + path, {...options, signal: options.signal ?? AbortSignal.timeout(20_000)});
  const data = await response.json();
  if (!response.ok) throw new Error(typeof data.detail === 'string' ? data.detail : `Request failed (HTTP ${response.status}).`);
  return data as T;
}
