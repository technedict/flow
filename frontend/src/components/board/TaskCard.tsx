import type { Task } from "../../types/task";

const priorityColors: Record<string, string> = {
  low: "bg-gray-100 text-gray-600",
  medium: "bg-blue-100 text-blue-700",
  high: "bg-orange-100 text-orange-700",
  urgent: "bg-red-100 text-red-700",
};

interface TaskCardProps {
  task: Task;
  onClick: (taskId: string) => void;
}

export function TaskCard({ task, onClick }: TaskCardProps) {
  return (
    <div
      onClick={() => onClick(task.id)}
      className="cursor-pointer rounded-lg border border-gray-200 bg-white p-3 shadow-sm hover:shadow-md transition-shadow"
    >
      <h4 className="text-sm font-medium text-gray-900 line-clamp-2">{task.title}</h4>
      <div className="mt-2 flex items-center gap-2">
        <span className={`inline-block rounded px-1.5 py-0.5 text-xs font-medium ${priorityColors[task.priority] || priorityColors.medium}`}>
          {task.priority}
        </span>
        {task.due_date && (
          <span className="text-xs text-gray-500">{task.due_date}</span>
        )}
      </div>
      {task.assigned_to && (
        <div className="mt-2">
          <span className="inline-block h-6 w-6 rounded-full bg-gray-300 text-center text-xs leading-6 text-white">
            {task.assigned_to.charAt(0).toUpperCase()}
          </span>
        </div>
      )}
    </div>
  );
}
