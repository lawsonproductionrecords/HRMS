import axios from "axios";
import { createClient } from "@supabase/supabase-js";

export const supabase = createClient(
  process.env.NEXT_PUBLIC_SUPABASE_URL!,
  process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!
);

// On Vercel: /api/* is served by the Python function (same domain, no CORS)
// In dev: next.config.js rewrites /api/* → localhost:8000
const api = axios.create({
  baseURL: "/api/v1",
  headers: { "Content-Type": "application/json" },
});

api.interceptors.request.use(async (config) => {
  const { data: { session } } = await supabase.auth.getSession();
  if (session?.access_token) {
    config.headers.Authorization = `Bearer ${session.access_token}`;
  }
  return config;
});

api.interceptors.response.use(
  (res) => res,
  async (err) => {
    if (err.response?.status === 401) {
      await supabase.auth.signOut();
      window.location.href = "/login";
    }
    return Promise.reject(err);
  }
);

export default api;

// ─── Typed API helpers ───────────────────────────────────────────────────────

export const employeeApi = {
  list:          (p?: object) => api.get("/employees", { params: p }),
  get:           (id: string) => api.get(`/employees/${id}`),
  me:            ()           => api.get("/employees/me"),
  create:        (d: unknown) => api.post("/employees", d),
  update:        (id: string, d: unknown) => api.patch(`/employees/${id}`, d),
  orgChart:      ()           => api.get("/employees/org-chart"),
  directReports: (id: string) => api.get(`/employees/${id}/direct-reports`),
  departments:   ()           => api.get("/employees/meta/departments"),
  designations:  ()           => api.get("/employees/meta/designations"),
};

export const attendanceApi = {
  checkin:     (d: unknown)                      => api.post("/attendance/checkin", d),
  myAttendance:(month: number, year: number)     => api.get("/attendance/my-attendance", { params: { month, year } }),
  list:        (p?: object)                      => api.get("/attendance", { params: p }),
  summary:     (id: string, month: number, year: number) => api.get(`/attendance/summary/${id}`, { params: { month, year } }),
};

export const leaveApi = {
  types:         ()           => api.get("/leaves/types"),
  balance:       (id: string, year?: number) => api.get(`/leaves/balance/${id}`, { params: { year } }),
  applications:  (p?: object) => api.get("/leaves/applications", { params: p }),
  apply:         (d: unknown) => api.post("/leaves/applications", d),
  updateStatus:  (id: string, d: unknown) => api.patch(`/leaves/applications/${id}`, d),
};

export const payrollApi = {
  mySlips:    ()            => api.get("/payroll/slips/me"),
  slips:      (id: string)  => api.get(`/payroll/slips/${id}`),
  generate:   (d: unknown)  => api.post("/payroll/generate-slip", d),
  structures: ()            => api.get("/payroll/structures"),
};

export const recruitmentApi = {
  jobs:                (p?: object)  => api.get("/recruitment/jobs", { params: p }),
  createJob:           (d: unknown)  => api.post("/recruitment/jobs", d),
  applicants:          (p?: object)  => api.get("/recruitment/applicants", { params: p }),
  createApplicant:     (d: unknown)  => api.post("/recruitment/applicants", d),
  updateApplicantStatus: (id: string, status: string) =>
    api.patch(`/recruitment/applicants/${id}/status`, null, { params: { status } }),
  createInterview:     (d: unknown)  => api.post("/recruitment/interviews", d),
  submitFeedback:      (ivId: string, d: unknown) => api.post(`/recruitment/interviews/${ivId}/feedback`, d),
};

export const performanceApi = {
  cycles:         ()            => api.get("/performance/cycles"),
  kras:           ()            => api.get("/performance/kras"),
  appraisals:     (p?: object)  => api.get("/performance/appraisals", { params: p }),
  createAppraisal:(d: unknown)  => api.post("/performance/appraisals", d),
  goals:          (p?: object)  => api.get("/performance/goals", { params: p }),
  createGoal:     (d: unknown)  => api.post("/performance/goals", d),
  updateProgress: (id: string, progress: number) =>
    api.patch(`/performance/goals/${id}/progress`, null, { params: { progress } }),
  submitFeedback: (d: unknown)  => api.post("/performance/feedback", d),
};

export const expenseApi = {
  types:   ()            => api.get("/expenses/types"),
  list:    (p?: object)  => api.get("/expenses", { params: p }),
  get:     (id: string)  => api.get(`/expenses/${id}`),
  submit:  (d: unknown)  => api.post("/expenses", d),
  approve: (id: string, approved: boolean) =>
    api.patch(`/expenses/${id}/approve`, null, { params: { approved } }),
};

export const trainingApi = {
  programs:   ()            => api.get("/training/programs"),
  events:     (p?: object)  => api.get("/training/events", { params: p }),
  enroll:     (id: string)  => api.post(`/training/events/${id}/enroll`),
  myTraining: ()            => api.get("/training/my-training"),
  createProgram: (d: unknown) => api.post("/training/programs", d),
  createEvent:   (d: unknown) => api.post("/training/events", d),
  recordResult:  (d: unknown) => api.post("/training/results", d),
};
