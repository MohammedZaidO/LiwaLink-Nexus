/* Typed API client for LiwaLink Nexus FastAPI backend (proxied via /api/*). */

const API_BASE = (process.env.NEXT_PUBLIC_API_URL || "").replace(/\/$/, "");

let _fallbackSessionId = "";

export function getDemoSessionId(): string {
  if (typeof window === "undefined") return "";
  const key = "liwalink_demo_session";
  const gen = () => {
    const rand =
      typeof crypto !== "undefined" && "randomUUID" in crypto
        ? crypto.randomUUID().replace(/-/g, "").slice(0, 12)
        : Math.random().toString(36).slice(2, 14);
    return `demo-${rand}`;
  };
  try {
    let sid = window.sessionStorage.getItem(key);
    if (!sid) {
      sid = gen();
      window.sessionStorage.setItem(key, sid);
    }
    return sid;
  } catch {
    if (!_fallbackSessionId) _fallbackSessionId = gen();
    return _fallbackSessionId;
  }
}

async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const sid = getDemoSessionId();
  const url = API_BASE ? `${API_BASE}${path}` : path;
  const res = await fetch(url, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(sid ? { "X-Demo-Session": sid } : {}),
      ...(init?.headers || {}),
    },
    cache: "no-store",
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || `Request failed (${res.status})`);
  }
  return res.json();
}

export const api = {
  health: () => apiFetch<any>("/api/health"),
  resetDemo: () => apiFetch<any>("/api/admin/reset-demo", { method: "POST" }),

  listProducers: (params?: { category?: string; small_only?: boolean }) => {
    const q = new URLSearchParams();
    if (params?.category) q.set("category", params.category);
    if (params?.small_only) q.set("small_only", "true");
    return apiFetch<any[]>(`/api/producers?${q.toString()}`);
  },
  getProducer: (id: string) => apiFetch<any>(`/api/producers/${id}`),
  onboardProducer: (body: any) =>
    apiFetch<any>("/api/producers", { method: "POST", body: JSON.stringify(body) }),
  setProducerAvailability: (id: string, is_available: boolean) =>
    apiFetch<any>(`/api/producers/${id}/availability`, {
      method: "PATCH",
      body: JSON.stringify({ is_available }),
    }),
  updateInventory: (producerId: string, productId: string, body: any) =>
    apiFetch<any>(`/api/producers/${producerId}/products/${productId}`, {
      method: "PATCH",
      body: JSON.stringify(body),
    }),

  listProducts: (category?: string) => {
    const q = category ? `?category=${encodeURIComponent(category)}` : "";
    return apiFetch<any[]>(`/api/products${q}`);
  },

  getPassport: (id: string) => apiFetch<any>(`/api/passports/${id}`),
  createPassport: (body: any) =>
    apiFetch<any>("/api/passports", { method: "POST", body: JSON.stringify(body) }),
  updatePassportConsent: (id: string, body: any) =>
    apiFetch<any>(`/api/passports/${id}/consent`, {
      method: "PATCH",
      body: JSON.stringify(body),
    }),
  stampPassport: (id: string, body: { producer_id?: string; qr_code_token?: string }) =>
    apiFetch<any>(`/api/passports/${id}/stamps`, {
      method: "POST",
      body: JSON.stringify(body),
    }),

  optimize: (body: any) =>
    apiFetch<any>("/api/optimize", { method: "POST", body: JSON.stringify(body) }),
  compileOpportunity: (body: any) =>
    apiFetch<any>("/api/opportunities/compile", { method: "POST", body: JSON.stringify(body) }),
  createOrder: (body: any) =>
    apiFetch<any>("/api/orders", { method: "POST", body: JSON.stringify(body) }),
  listOrders: () => apiFetch<any[]>("/api/orders"),
  getOrder: (id: string) => apiFetch<any>(`/api/orders/${id}`),
  confirmOrder: (id: string) =>
    apiFetch<any>(`/api/orders/${id}/confirm`, { method: "POST" }),
  triggerDisruption: (orderId: string, body: any) =>
    apiFetch<any>(`/api/orders/${orderId}/disrupt`, {
      method: "POST",
      body: JSON.stringify(body),
    }),
  approveDisruption: (disruptionId: string, approved: boolean) =>
    apiFetch<any>(`/api/disruptions/${disruptionId}/approve`, {
      method: "POST",
      body: JSON.stringify({ approved, actor_role: "operations_manager" }),
    }),

  businessDashboard: (producerId: string) =>
    apiFetch<any>(`/api/business/${producerId}/dashboard`),

  forecast: (params: {
    product_id?: string;
    producer_id?: string;
    horizon_days?: number;
    festival_multiplier?: number;
    repeat_lift_pct?: number;
    daily_capacity_override?: number;
  }) => {
    const q = new URLSearchParams();
    if (params.product_id) q.set("product_id", params.product_id);
    if (params.producer_id) q.set("producer_id", params.producer_id);
    if (params.horizon_days) q.set("horizon_days", String(params.horizon_days));
    if (params.festival_multiplier !== undefined)
      q.set("festival_multiplier", String(params.festival_multiplier));
    if (params.repeat_lift_pct !== undefined)
      q.set("repeat_lift_pct", String(params.repeat_lift_pct));
    if (params.daily_capacity_override !== undefined)
      q.set("daily_capacity_override", String(params.daily_capacity_override));
    return apiFetch<any>(`/api/forecast?${q.toString()}`);
  },

  recommendations: (params: {
    query?: string;
    passport_id?: string;
    budget_aed?: number;
    category?: string;
    season_context?: string;
  }) => {
    const q = new URLSearchParams();
    if (params.query) q.set("query", params.query);
    if (params.passport_id) q.set("passport_id", params.passport_id);
    if (params.budget_aed !== undefined && !Number.isNaN(params.budget_aed))
      q.set("budget_aed", String(params.budget_aed));
    if (params.category) q.set("category", params.category);
    if (params.season_context) q.set("season_context", params.season_context);
    return apiFetch<any>(`/api/recommendations?${q.toString()}`);
  },

  impact: () => apiFetch<any>("/api/impact"),
  digitalTwin: () => apiFetch<any>("/api/digital-twin"),
  researchValidation: () => apiFetch<any>("/api/research/validation"),

  agentChat: (body: { message: string; lang?: string; role?: string; producer_id?: string }) =>
    apiFetch<any>("/api/agent/chat", { method: "POST", body: JSON.stringify(body) }),
};
