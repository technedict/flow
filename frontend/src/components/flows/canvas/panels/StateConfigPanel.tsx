import type { FlowState } from "../../../../types/flow";

interface StateConfigPanelProps {
  state: FlowState;
  onClose: () => void;
  onDelete: (stateId: string) => void;
}

export function StateConfigPanel({ state, onClose, onDelete }: StateConfigPanelProps) {
  return (
    <div className="absolute right-0 top-0 h-full w-72 border-l border-gray-200 bg-white p-4 shadow-lg z-10">
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-semibold text-gray-900">State Configuration</h3>
        <button onClick={onClose} className="text-gray-400 hover:text-gray-600 text-lg">&times;</button>
      </div>
      <div className="mt-4 space-y-3">
        <div>
          <label className="block text-xs font-medium text-gray-500">Name</label>
          <p className="text-sm text-gray-900">{state.name}</p>
        </div>
        <div>
          <label className="block text-xs font-medium text-gray-500">Shape</label>
          <p className="text-sm text-gray-900 capitalize">{state.shape.replace("_", " ")}</p>
        </div>
        <div>
          <label className="block text-xs font-medium text-gray-500">Color</label>
          <div className="flex items-center gap-2">
            <div className="h-5 w-5 rounded border" style={{ backgroundColor: state.color }} />
            <span className="text-sm text-gray-600">{state.color}</span>
          </div>
        </div>
        <div className="flex gap-4">
          <div>
            <label className="block text-xs font-medium text-gray-500">Start state</label>
            <p className="text-sm text-gray-900">{state.is_start ? "Yes" : "No"}</p>
          </div>
          <div>
            <label className="block text-xs font-medium text-gray-500">End state</label>
            <p className="text-sm text-gray-900">{state.is_end ? "Yes" : "No"}</p>
          </div>
        </div>
      </div>
      <div className="mt-6 border-t pt-4">
        <button onClick={() => onDelete(state.id)} className="w-full rounded-md bg-red-50 px-3 py-2 text-sm text-red-600 hover:bg-red-100">Delete state</button>
      </div>
    </div>
  );
}
