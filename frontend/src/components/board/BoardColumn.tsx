import { Droppable, Draggable } from "@hello-pangea/dnd";
import { TaskCard } from "./TaskCard";
import type { Task } from "../../types/task";
import type { FlowState } from "../../types/flow";

interface BoardColumnProps {
  state: FlowState;
  tasks: Task[];
  onTaskClick: (taskId: string) => void;
}

export function BoardColumn({ state, tasks, onTaskClick }: BoardColumnProps) {
  return (
    <div className="flex w-72 flex-shrink-0 flex-col rounded-lg bg-gray-100">
      <div className="flex items-center gap-2 px-3 py-2">
        <div className="h-3 w-3 rounded-full" style={{ backgroundColor: state.color }} />
        <h3 className="text-sm font-semibold text-gray-700">{state.name}</h3>
        <span className="ml-auto text-xs text-gray-400">{tasks.length}</span>
      </div>
      <Droppable droppableId={state.id}>
        {(provided, snapshot) => (
          <div
            ref={provided.innerRef}
            {...provided.droppableProps}
            className={`flex-1 space-y-2 overflow-y-auto p-2 ${snapshot.isDraggingOver ? "bg-blue-50" : ""}`}
            style={{ minHeight: 100 }}
          >
            {tasks.map((task, index) => (
              <Draggable key={task.id} draggableId={task.id} index={index}>
                {(provided) => (
                  <div
                    ref={provided.innerRef}
                    {...provided.draggableProps}
                    {...provided.dragHandleProps}
                  >
                    <TaskCard task={task} onClick={onTaskClick} />
                  </div>
                )}
              </Draggable>
            ))}
            {provided.placeholder}
          </div>
        )}
      </Droppable>
    </div>
  );
}
