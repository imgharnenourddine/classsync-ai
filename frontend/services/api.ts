import type { Page } from "../types/api";

export class ApiError extends Error {
  readonly status: number;

  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

export function createApi(base: string, token?: string, onExpired?: () => void) {
  async function request(path: string, init: RequestInit = {}) {
    const headers = new Headers(init.headers);
    if (token) headers.set("Authorization", `Bearer ${token}`);
    if (typeof init.body === "string") headers.set("Content-Type", "application/json");

    let response: Response;
    try {
      response = await fetch(`${base.replace(/\/$/, "")}${path}`, { ...init, headers, cache: "no-store" });
    } catch (error) {
      if (init.signal?.aborted) throw error;
      throw new ApiError(0, "ClassSync could not reach the server. Check your connection and try again.");
    }

    if (!response.ok) {
      if (response.status === 401) onExpired?.();
      const payload = await response.json().catch(() => null);
      throw new ApiError(response.status, payload?.error?.message ?? "The request failed. Try again.");
    }
    return response;
  }

  async function json<T>(path: string, init?: RequestInit): Promise<T> {
    const response = await request(path, init);
    return response.json();
  }

  return {
    json,
    post<T>(path: string, body: object | FormData) {
      return json<T>(path, { method: "POST", body: body instanceof FormData ? body : JSON.stringify(body) });
    },
    async list<T>(path: string, signal?: AbortSignal) {
      const rows: T[] = [];
      let offset = 0;
      const separator = path.includes("?") ? "&" : "?";
      for (;;) {
        const page = await json<Page<T>>(`${path}${separator}limit=100&offset=${offset}`, { signal });
        rows.push(...page.items);
        offset += page.items.length;
        if (!page.items.length || offset >= page.total) return rows;
      }
    },
    async remove(path: string) {
      await request(path, { method: "DELETE" });
    },
    patch<T>(path: string, body: object) {
      return json<T>(path, { method: "PATCH", body: JSON.stringify(body) });
    },
    async file(path: string) {
      return (await request(path)).blob();
    },
  };
}

export const apiBase = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";
