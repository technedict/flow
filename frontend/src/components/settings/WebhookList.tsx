import type { Webhook } from "../../types/integration";

interface WebhookListProps { webhooks: Webhook[]; }

export function WebhookList({ webhooks }: WebhookListProps) {
  if (webhooks.length === 0) return <p className="text-sm text-gray-400">No webhooks configured.</p>;
  return (
    <div className="space-y-2">
      {webhooks.map((w) => (
        <div key={w.id} className="flex items-center justify-between rounded-lg border border-gray-200 bg-white p-3">
          <div>
            <p className="text-sm font-medium text-gray-900 truncate max-w-xs">{w.url}</p>
            <p className="text-xs text-gray-500">{w.events.join(", ")}</p>
          </div>
        </div>
      ))}
    </div>
  );
}
