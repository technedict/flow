import { useState } from "react";
import { useParams } from "react-router-dom";
import { useIntegrations, useDisconnectIntegration, useWebhooks, useCreateWebhook, useApiKeys, useGenerateApiKey, useRevokeApiKey } from "../hooks/useIntegrations";
import { useMembers } from "../hooks/useTeams";
import { IntegrationCard } from "../components/settings/IntegrationCard";
import { WebhookList } from "../components/settings/WebhookList";
import { CreateWebhookModal } from "../components/settings/CreateWebhookModal";
import { ApiKeyList } from "../components/settings/ApiKeyList";
import { CreateApiKeyModal } from "../components/settings/CreateApiKeyModal";

export default function TeamSettingsPage() {
  const { teamId } = useParams<{ teamId: string }>();
  const { data: integrations } = useIntegrations(teamId!);
  const disconnect = useDisconnectIntegration(teamId!);
  const { data: webhooks } = useWebhooks(teamId!);
  const createWebhook = useCreateWebhook(teamId!);
  const { data: apiKeys } = useApiKeys(teamId!);
  const generateKey = useGenerateApiKey(teamId!);
  const revokeKey = useRevokeApiKey(teamId!);
  const { data: members } = useMembers(teamId!);

  const [showWebhookModal, setShowWebhookModal] = useState(false);
  const [showKeyModal, setShowKeyModal] = useState(false);
  const [newKey, setNewKey] = useState<string | null>(null);

  const handleCreateWebhook = (url: string, events: string[]) => {
    createWebhook.mutate({ url, events }, { onSuccess: () => setShowWebhookModal(false) });
  };

  const handleGenerateKey = (name: string, scope: string) => {
    generateKey.mutate({ name, scope }, {
      onSuccess: (data) => { setShowKeyModal(false); setNewKey(data.key); },
    });
  };

  return (
    <div className="mx-auto max-w-3xl px-4 py-12">
      <h1 className="text-2xl font-bold text-gray-900">Team Settings</h1>

      {/* Members */}
      <section className="mt-8">
        <h2 className="text-lg font-semibold text-gray-900">Members</h2>
        <div className="mt-3 space-y-2">
          {members?.map((m) => (
            <div key={m.id} className="flex items-center justify-between rounded-lg border border-gray-200 bg-white p-3">
              <div>
                <p className="text-sm font-medium text-gray-900">{m.user_name}</p>
                <p className="text-xs text-gray-500">{m.user_email}</p>
              </div>
              <span className="rounded-full bg-gray-100 px-2 py-0.5 text-xs text-gray-600">{m.role}</span>
            </div>
          ))}
        </div>
      </section>

      {/* Integrations */}
      <section className="mt-8">
        <h2 className="text-lg font-semibold text-gray-900">Integrations</h2>
        <div className="mt-3 space-y-2">
          {integrations?.map((i) => (
            <IntegrationCard key={i.id} integration={i} onDisconnect={(id) => disconnect.mutate(id)} />
          ))}
          {(!integrations || integrations.length === 0) && <p className="text-sm text-gray-400">No integrations connected.</p>}
        </div>
      </section>

      {/* Webhooks */}
      <section className="mt-8">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-semibold text-gray-900">Webhooks</h2>
          <button onClick={() => setShowWebhookModal(true)} className="rounded-md bg-blue-600 px-3 py-1.5 text-sm text-white hover:bg-blue-700">Add webhook</button>
        </div>
        <div className="mt-3">
          <WebhookList webhooks={webhooks || []} />
        </div>
      </section>

      {/* API Keys */}
      <section className="mt-8">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-semibold text-gray-900">API Keys</h2>
          <button onClick={() => setShowKeyModal(true)} className="rounded-md bg-blue-600 px-3 py-1.5 text-sm text-white hover:bg-blue-700">Generate key</button>
        </div>
        {newKey && (
          <div className="mt-3 rounded-md border border-green-200 bg-green-50 p-3">
            <p className="text-sm font-medium text-green-800">New API key (copy now — it won't be shown again):</p>
            <code className="mt-1 block text-sm text-green-900 break-all">{newKey}</code>
            <button onClick={() => setNewKey(null)} className="mt-2 text-xs text-green-600 hover:underline">Dismiss</button>
          </div>
        )}
        <div className="mt-3">
          <ApiKeyList apiKeys={apiKeys || []} onRevoke={(id) => revokeKey.mutate(id)} />
        </div>
      </section>

      <CreateWebhookModal open={showWebhookModal} onClose={() => setShowWebhookModal(false)} onSubmit={handleCreateWebhook} loading={createWebhook.isPending} />
      <CreateApiKeyModal open={showKeyModal} onClose={() => setShowKeyModal(false)} onSubmit={handleGenerateKey} loading={generateKey.isPending} />
    </div>
  );
}
