import { useQuery } from "@tanstack/react-query";
import { getMe } from "../api/auth";
import { useAuthStore } from "../stores/auth";
import { useEffect } from "react";

export function useAuth() {
  const { isAuthenticated, user, setUser, logout } = useAuthStore();
  const { data, isError } = useQuery({
    queryKey: ["me"],
    queryFn: getMe,
    enabled: isAuthenticated && !user,
    retry: false,
  });

  useEffect(() => {
    if (data) setUser(data);
    if (isError) logout();
  }, [data, isError, setUser, logout]);

  return { user: user ?? data ?? null, isAuthenticated, logout };
}
