/**
 * API client — thin wrapper around axios targeting the FastAPI backend.
 * Reads token from localStorage (client-side only).
 */

import axios from "axios";

const BASE_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export const api = axios.create({
  baseURL: BASE_URL,
  headers: { "Content-Type": "application/json" },
});

// Attach JWT token on every request
api.interceptors.request.use((config) => {
  if (typeof window !== "undefined") {
    const token = localStorage.getItem("access_token");
    if (token) config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Redirect to login on 401
api.interceptors.response.use(
  (r) => r,
  (error) => {
    if (error.response?.status === 401 && typeof window !== "undefined") {
      localStorage.removeItem("access_token");
      window.location.href = "/login";
    }
    return Promise.reject(error);
  }
);

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

/** Format a number in Indian number system: 1234567 → ₹12,34,567 */
export function formatINR(value: number | string | null | undefined): string {
  if (value === null || value === undefined) return "₹0";
  const num = Math.abs(Number(value));
  const isNeg = Number(value) < 0;
  const s = Math.floor(num).toString();

  let result: string;
  if (s.length <= 3) {
    result = s;
  } else {
    const last3 = s.slice(-3);
    const rest = s.slice(0, -3);
    const groups: string[] = [];
    for (let i = rest.length; i > 0; i -= 2) {
      groups.unshift(rest.slice(Math.max(0, i - 2), i));
    }
    result = groups.join(",") + "," + last3;
  }

  return `${isNeg ? "−" : ""}₹${result}`;
}

/** Format a percentage with 1 decimal place */
export function formatPct(value: number | null | undefined): string {
  if (value === null || value === undefined) return "—";
  return `${value > 0 ? "+" : ""}${Number(value).toFixed(1)}%`;
}
