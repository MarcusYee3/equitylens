import axios from "axios";

const baseURL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api";

export const api = axios.create({ baseURL });

export const listEquities = (params) => api.get("/equities/", { params }).then((r) => r.data);
export const getEquity = (ticker) => api.get(`/equities/${ticker}/`).then((r) => r.data);
export const getEquityNews = (ticker) => api.get(`/equities/${ticker}/news/`).then((r) => r.data);
export const triggerScoringJob = (ticker) =>
  api.post("/scoring-jobs/", ticker ? { ticker } : {}).then((r) => r.data);

export const listBenchmarkRuns = () => api.get("/benchmark-runs/").then((r) => r.data);
export const getBenchmarkRun = (id) => api.get(`/benchmark-runs/${id}/`).then((r) => r.data);
export const triggerBenchmarkRun = (sampleSize) =>
  api.post("/benchmark-runs/", { sample_size: sampleSize }).then((r) => r.data);
