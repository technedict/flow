import { useState } from "react";

const EVENTS = ["task.created", "task.updated", "task.transitioned", "task.assigned", "task.claimed", "flow.created", "flow.updated", "member.joined", "member.removed"];

interface Props { open: boolean; onClose: () => void; onSubmit: (url: string, events: string[]) => void; loading?: boolean; }

export function CreateWebhookModal({ open, onClose, onSubmit, loading }: Props) {
  const [url, setUrl] = useState("");
  const [selected, setSelected] = useState<string[]>([]);
  if (!open) return null;

  const toggle = (event: string) => setSelected((s) => s.includes(event) ? s.filter((e) => e !== event) : [...s, event]);
  const handleSubmit = (e: React.FormEvent) => { e.preventDefault(); onSubmit(url, selected); setUrl(""); setSelected([]); };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
      <div className="w-full max-w-md rounded-lg bg-white p-6 shadow-xl">
        <h2 className="text-lg font-semibold text-gray-900">Add webhook</h2>
        <form onSubmit={handleSubmit} className="mt-4 space-y-4">
          <div>
            <label htmlFor="webhook-url" className="block text-sm font-medium text-gray-700">URL</label>
            <input id="webhook-url" type="url" value={url} onChange={(e) => setUrl(e.target.value)} required className="mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 shadow-sm focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500" />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">Events</label>
            <div className="grid grid-cols-2 gap-1">
              {EVENTS.map((ev) => (
                <label key={ev} className="flex items-center gap-2 text-sm">
                  <input type="checkbox" checked={selected.includes(ev)} onChange={() => toggle(ev)} /> {ev}
                </label>
              ))}
            </div>
          </div>
          <div className="flex justify-end gap-3">
            <button type="button" onClick={onClose} className="rounded-md px-4 py-2 text-sm text-gray-700 hover:bg-gray-100">Cancel</button>
            <button type="submit" disabled={loading || selected.length === 0} className="rounded-md bg-blue-600 px-4 py-2 text-sm text-white hover:bg-blue-700 disabled:opacity-50">{loading ? "Adding..." : "Add"}</button>
          </div>
        </form>
      </div>
    </div>
  );
}
