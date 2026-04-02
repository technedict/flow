import { useTask, useTaskHistory } from "../../hooks/useTasks";

interface TaskDetailDrawerProps {
  taskId: string;
  onClose: () => void;
}

export function TaskDetailDrawer({ taskId, onClose }: TaskDetailDrawerProps) {
  const { data: task } = useTask(taskId);
  const { data: history } = useTaskHistory(taskId);

  if (!task) return null;

  return (
    <div className="fixed inset-y-0 right-0 z-40 w-96 border-l border-gray-200 bg-white shadow-xl overflow-y-auto">
      <div className="flex items-center justify-between border-b border-gray-200 px-4 py-3">
        <h2 className="text-lg font-semibold text-gray-900">{task.title}</h2>
        <button onClick={onClose} className="text-gray-400 hover:text-gray-600 text-lg">&times;</button>
      </div>

      <div className="p-4 space-y-4">
        {task.description && (
          <div>
            <label className="block text-xs font-medium text-gray-500">Description</label>
            <p className="mt-1 text-sm text-gray-700">{task.description}</p>
          </div>
        )}

        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-medium text-gray-500">Priority</label>
            <p className="mt-1 text-sm text-gray-900 capitalize">{task.priority}</p>
          </div>
          <div>
            <label className="block text-xs font-medium text-gray-500">Due date</label>
            <p className="mt-1 text-sm text-gray-900">{task.due_date || "None"}</p>
          </div>
        </div>

        <div>
          <label className="block text-xs font-medium text-gray-500">Assigned to</label>
          <p className="mt-1 text-sm text-gray-900">{task.assigned_to || "Unassigned"}</p>
        </div>

        <div className="border-t pt-4">
          <h3 className="text-sm font-semibold text-gray-900">History</h3>
          <div className="mt-2 space-y-3">
            {history?.map((h) => (
              <div key={h.id} className="text-sm">
                <p className="text-gray-600">
                  {h.comment || "State changed"}
                </p>
                <p className="text-xs text-gray-400">
                  {new Date(h.timestamp).toLocaleString()}
                </p>
              </div>
            ))}
            {(!history || history.length === 0) && (
              <p className="text-sm text-gray-400">No history yet</p>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
