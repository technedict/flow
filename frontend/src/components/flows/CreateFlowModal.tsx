import { useState } from "react";

const TEMPLATES = [
  { value: "", label: "Blank canvas", description: "Start from scratch" },
  { value: "simple", label: "Simple", description: "To Do → In Progress → Done" },
  { value: "standard", label: "Standard", description: "Backlog → Assigned → In Progress → Review → Done" },
  { value: "bug_tracking", label: "Bug Tracking", description: "Reported → Triaged → In Progress → Testing → Resolved → Closed" },
];

interface CreateFlowModalProps { open: boolean; onClose: () => void; onSubmit: (name: string, template?: string) => void; loading?: boolean; }

export function CreateFlowModal({ open, onClose, onSubmit, loading }: CreateFlowModalProps) {
  const [name, setName] = useState("");
  const [template, setTemplate] = useState("");
  if (!open) return null;

  const handleSubmit = (e: React.FormEvent) => { e.preventDefault(); onSubmit(name, template || undefined); setName(""); setTemplate(""); };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
      <div className="w-full max-w-lg rounded-lg bg-white p-6 shadow-xl">
        <h2 className="text-lg font-semibold text-gray-900">Create a flow</h2>
        <form onSubmit={handleSubmit} className="mt-4 space-y-4">
          <div>
            <label htmlFor="flow-name" className="block text-sm font-medium text-gray-700">Flow name</label>
            <input id="flow-name" type="text" value={name} onChange={(e) => setName(e.target.value)} required className="mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 shadow-sm focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500" />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">Template</label>
            <div className="space-y-2">
              {TEMPLATES.map((t) => (
                <label key={t.value} className={`flex items-start gap-3 rounded-md border p-3 cursor-pointer ${template === t.value ? "border-blue-500 bg-blue-50" : "border-gray-200 hover:border-gray-300"}`}>
                  <input type="radio" name="template" value={t.value} checked={template === t.value} onChange={(e) => setTemplate(e.target.value)} className="mt-0.5" />
                  <div>
                    <div className="text-sm font-medium text-gray-900">{t.label}</div>
                    <div className="text-xs text-gray-500">{t.description}</div>
                  </div>
                </label>
              ))}
            </div>
          </div>
          <div className="flex justify-end gap-3">
            <button type="button" onClick={onClose} className="rounded-md px-4 py-2 text-sm text-gray-700 hover:bg-gray-100">Cancel</button>
            <button type="submit" disabled={loading} className="rounded-md bg-blue-600 px-4 py-2 text-sm text-white hover:bg-blue-700 disabled:opacity-50">{loading ? "Creating..." : "Create"}</button>
          </div>
        </form>
      </div>
    </div>
  );
}
