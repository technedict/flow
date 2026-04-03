import api from "./client";
import type { Integration, Webhook, ApiKey, ApiKeyCreated } from "../types/integration";

export async function connectIntegration(teamId: string, provider: string, config: Record<string, unknown> = {}): Promise<Integration> {
  const { data } = await api.post<Integration>(`/teams/${teamId}/integrations`, { provider, config });
  return data;
}

export async function listIntegrations(teamId: string): Promise<Integration[]> {
  const { data } = await api.get<Integration[]>(`/teams/${teamId}/integrations`);
  return data;
}

export async function disconnectIntegration(integrationId: string): Promise<void> {
  await api.delete(`/integrations/${integrationId}`);
}

export async function createWebhook(teamId: string, url: string, events: string[]): Promise<Webhook> {
  const { data } = await api.post<Webhook>(`/teams/${teamId}/webhooks`, { url, events });
  return data;
}

export async function listWebhooks(teamId: string): Promise<Webhook[]> {
  const { data } = await api.get<Webhook[]>(`/teams/${teamId}/webhooks`);
  return data;
}

export async function generateApiKey(teamId: string, name: string, scope: string = "read_write"): Promise<ApiKeyCreated> {
  const { data } = await api.post<ApiKeyCreated>(`/teams/${teamId}/api-keys`, { name, scope });
  return data;
}

export async function listApiKeys(teamId: string): Promise<ApiKey[]> {
  const { data } = await api.get<ApiKey[]>(`/teams/${teamId}/api-keys`);
  return data;
}

export async function revokeApiKey(keyId: string): Promise<void> {
  await api.delete(`/api-keys/${keyId}`);
}
