import api from "./client";
import type { User, TokenResponse } from "../types";

export async function register(
  email: string,
  password: string,
  name: string
): Promise<User> {
  const { data } = await api.post<User>("/auth/register", {
    email,
    password,
    name,
  });
  return data;
}

export async function login(
  email: string,
  password: string
): Promise<TokenResponse> {
  const { data } = await api.post<TokenResponse>("/auth/login", {
    email,
    password,
  });
  return data;
}

export async function getMe(): Promise<User> {
  const { data } = await api.get<User>("/auth/me");
  return data;
}
