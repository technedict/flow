import type { Integration } from "../../types/integration";

const PROVIDER_LABELS: Record<string, string> = { slack: "Slack", notion: "Notion", google_meet: "Google Meet" };

interface IntegrationCardProps { integration: Integration; onDisconnect: (id: string) => void; }

export function IntegrationCard({ integration, onDisconnect }: IntegrationCardProps) {
  return (
    <div className="flex items-center justify-between rounded-lg border border-gray-200 bg-white p-4">
      <div>
        <h4 className="text-sm font-semibold text-gray-900">{PROVIDER_LABELS[integration.provider] || integration.provider}</h4>
        <p className="text-xs text-gray-500">{integration.enabled ? "Connected" : "Disabled"}</p>
      </div>
      <button onClick={() => onDisconnect(integration.id)} className="text-sm text-red-600 hover:text-red-700">Disconnect</button>
    </div>
  );
}
