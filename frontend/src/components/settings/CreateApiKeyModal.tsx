import { useState } from "react";

interface Props { open: boolean; onClose: () => void; onSubmit: (name: string, scope: string) => void; loading?: boolean; }

export function CreateApiKeyModal({ open, onClose, onSubmit, loading }: Props) {
  const [name, setName] = useState("");
  const [scope, setScope] = useState("read_write");
  if (!open) return null;

  const handleSubmit = (e: React.FormEvent) => { e.preventDefault(); onSubmit(name, scope); setName(""); };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
      <div className="w-full max-w-md rounded-lg bg-white p-6 shadow-xl">
        <h2 className="text-lg font-semibold text-gray-900">Generate API key</h2>
        <form onSubmit={handleSubmit} className="mt-4 space-y-4">
          <div>
            <label htmlFor="key-name" className="block text-sm font-medium text-gray-700">Key name</label>
            <input id="key-name" type="text" value={name} onChange={(e) => setName(e.target.value)} required className="mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 shadow-sm focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500" />
          </div>
          <div>
            <label htmlFor="key-scope" className="block text-sm font-medium text-gray-700">Scope</label>
            <select id="key-scope" value={scope} onChange={(e) => setScope(e.target.value)} className="mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 shadow-sm focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500">
              <option value="read_only">Read only</option>
              <option value="read_write">Read &amp; write</option>
              <option value="admin">Admin</option>
            </select>
          </div>
          <div className="flex justify-end gap-3">
            <button type="button" onClick={onClose} className="rounded-md px-4 py-2 text-sm text-gray-700 hover:bg-gray-100">Cancel</button>
            <button type="submit" disabled={loading} className="rounded-md bg-blue-600 px-4 py-2 text-sm text-white hover:bg-blue-700 disabled:opacity-50">{loading ? "Generating..." : "Generate"}</button>
          </div>
        </form>
      </div>
    </div>
  );
}
