import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { listIntegrations, connectIntegration, disconnectIntegration, listWebhooks, createWebhook, listApiKeys, generateApiKey, revokeApiKey } from "../api/integrations";

export function useIntegrations(teamId: string) {
  return useQuery({ queryKey: ["teams", teamId, "integrations"], queryFn: () => listIntegrations(teamId), enabled: !!teamId });
}

export function useConnectIntegration(teamId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ provider, config }: { provider: string; config?: Record<string, unknown> }) => connectIntegration(teamId, provider, config),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["teams", teamId, "integrations"] }),
  });
}

export function useDisconnectIntegration(teamId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => disconnectIntegration(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["teams", teamId, "integrations"] }),
  });
}

export function useWebhooks(teamId: string) {
  return useQuery({ queryKey: ["teams", teamId, "webhooks"], queryFn: () => listWebhooks(teamId), enabled: !!teamId });
}

export function useCreateWebhook(teamId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ url, events }: { url: string; events: string[] }) => createWebhook(teamId, url, events),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["teams", teamId, "webhooks"] }),
  });
}

export function useApiKeys(teamId: string) {
  return useQuery({ queryKey: ["teams", teamId, "api-keys"], queryFn: () => listApiKeys(teamId), enabled: !!teamId });
}

export function useGenerateApiKey(teamId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ name, scope }: { name: string; scope?: string }) => generateApiKey(teamId, name, scope),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["teams", teamId, "api-keys"] }),
  });
}

export function useRevokeApiKey(teamId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (keyId: string) => revokeApiKey(keyId),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["teams", teamId, "api-keys"] }),
  });
}
