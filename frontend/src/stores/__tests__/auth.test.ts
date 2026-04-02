import { describe, it, expect, beforeEach, vi } from "vitest";
import { useAuthStore } from "../auth";

// Mock localStorage
const localStorageMock = (() => {
  let store: Record<string, string> = {};
  return {
    getItem: (key: string) => store[key] || null,
    setItem: (key: string, value: string) => { store[key] = value; },
    removeItem: (key: string) => { delete store[key]; },
    clear: () => { store = {}; },
  };
})();
Object.defineProperty(window, "localStorage", { value: localStorageMock });

describe("useAuthStore", () => {
  beforeEach(() => {
    localStorage.clear();
    useAuthStore.getState().logout();
  });

  it("starts logged out", () => {
    const state = useAuthStore.getState();
    expect(state.user).toBeNull();
    expect(state.isAuthenticated).toBe(false);
  });

  it("setTokens stores tokens and marks authenticated", () => {
    useAuthStore.getState().setTokens("access123", "refresh456");
    expect(localStorage.getItem("access_token")).toBe("access123");
    expect(localStorage.getItem("refresh_token")).toBe("refresh456");
    expect(useAuthStore.getState().isAuthenticated).toBe(true);
  });

  it("logout clears everything", () => {
    useAuthStore.getState().setTokens("a", "b");
    useAuthStore.getState().setUser({ id: "1", email: "a@b.com", name: "A", avatar: null, created_at: "" });
    useAuthStore.getState().logout();
    expect(useAuthStore.getState().user).toBeNull();
    expect(useAuthStore.getState().isAuthenticated).toBe(false);
    expect(localStorage.getItem("access_token")).toBeNull();
  });
});
