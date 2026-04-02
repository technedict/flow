import { useState } from "react";
import { useParams, Link } from "react-router-dom";
import { useFlowDetail } from "../hooks/useFlows";
import { useTasks, useCreateTask, useTransitionTask } from "../hooks/useTasks";
import { useTaskWebSocket } from "../hooks/useWebSocket";
import { TaskBoard } from "../components/board/TaskBoard";
import { TaskDetailDrawer } from "../components/board/TaskDetailDrawer";
import { CreateTaskModal } from "../components/board/CreateTaskModal";
import { BoardFilters } from "../components/board/BoardFilters";

export default function TaskBoardPage() {
  const { teamId, flowId } = useParams<{ teamId: string; flowId: string }>();
  const { data: flowDetail, isLoading: flowLoading } = useFlowDetail(flowId!);

  const [priorityFilter, setPriorityFilter] = useState("");
  const filters = priorityFilter ? { priority: priorityFilter } : undefined;

  const { data: tasks, isLoading: tasksLoading } = useTasks(flowId!, filters);
  const createTask = useCreateTask(flowId!);
  const transitionTask = useTransitionTask(flowId!);
  useTaskWebSocket(flowId!);

  const [selectedTaskId, setSelectedTaskId] = useState<string | null>(null);
  const [showCreate, setShowCreate] = useState(false);

  const handleCreate = (data: { title: string; description?: string; priority?: string }) => {
    createTask.mutate(data, { onSuccess: () => setShowCreate(false) });
  };

  const handleTransition = (taskId: string, toStateId: string) => {
    transitionTask.mutate({ taskId, toStateId });
  };

  if (flowLoading || tasksLoading || !flowDetail) {
    return (
      <div className="flex items-center justify-center py-20">
        <div className="h-8 w-8 animate-spin rounded-full border-4 border-blue-600 border-t-transparent" />
      </div>
    );
  }

  return (
    <div className="flex h-[calc(100vh-56px)] flex-col">
      <div className="flex items-center gap-3 border-b border-gray-200 bg-white px-4 py-2">
        <Link to={`/teams/${teamId}/flows`} className="text-sm text-gray-500 hover:text-gray-700">&larr; Flows</Link>
        <span className="text-sm text-gray-300">|</span>
        <span className="text-sm font-medium text-gray-900">{flowDetail.name}</span>
        <Link to={`/teams/${teamId}/flows/${flowId}/design`} className="text-sm text-blue-600 hover:underline">Design</Link>
        <div className="ml-auto flex items-center gap-3">
          <BoardFilters priority={priorityFilter} onPriorityChange={setPriorityFilter} />
          <button onClick={() => setShowCreate(true)} className="rounded-md bg-blue-600 px-3 py-1.5 text-sm text-white hover:bg-blue-700">New task</button>
        </div>
      </div>

      <div className="flex-1 overflow-hidden">
        <TaskBoard
          states={flowDetail.states}
          transitions={flowDetail.transitions}
          tasks={tasks || []}
          onTaskClick={setSelectedTaskId}
          onTransition={handleTransition}
        />
      </div>

      {selectedTaskId && (
        <TaskDetailDrawer taskId={selectedTaskId} onClose={() => setSelectedTaskId(null)} />
      )}

      <CreateTaskModal open={showCreate} onClose={() => setShowCreate(false)} onSubmit={handleCreate} loading={createTask.isPending} />
    </div>
  );
}
