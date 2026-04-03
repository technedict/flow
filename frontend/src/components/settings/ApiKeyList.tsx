import type { ApiKey } from "../../types/integration";

interface Props { apiKeys: ApiKey[]; onRevoke: (id: string) => void; }

export function ApiKeyList({ apiKeys, onRevoke }: Props) {
  if (apiKeys.length === 0) return <p className="text-sm text-gray-400">No API keys.</p>;
  return (
    <div className="space-y-2">
      {apiKeys.map((k) => (
        <div key={k.id} className="flex items-center justify-between rounded-lg border border-gray-200 bg-white p-3">
          <div>
            <p className="text-sm font-medium text-gray-900">{k.name}</p>
            <p className="text-xs text-gray-500">{k.key_prefix}... &middot; {k.scope}</p>
          </div>
          <button onClick={() => onRevoke(k.id)} className="text-sm text-red-600 hover:text-red-700">Revoke</button>
        </div>
      ))}
    </div>
  );
}
