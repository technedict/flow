import { DragDropContext, type DropResult } from "@hello-pangea/dnd";
import { BoardColumn } from "./BoardColumn";
import type { Task } from "../../types/task";
import type { FlowState, FlowTransition } from "../../types/flow";

interface TaskBoardProps {
  states: FlowState[];
  transitions: FlowTransition[];
  tasks: Task[];
  onTaskClick: (taskId: string) => void;
  onTransition: (taskId: string, toStateId: string) => void;
}

export function TaskBoard({ states, transitions, tasks, onTaskClick, onTransition }: TaskBoardProps) {
  const tasksByState = (stateId: string) =>
    tasks.filter((t) => t.current_state_id === stateId);

  const isValidTransition = (fromStateId: string, toStateId: string) =>
    transitions.some(
      (t) => t.from_state_id === fromStateId && t.to_state_id === toStateId
    );

  const handleDragEnd = (result: DropResult) => {
    if (!result.destination) return;

    const fromStateId = result.source.droppableId;
    const toStateId = result.destination.droppableId;

    if (fromStateId === toStateId) return;

    if (!isValidTransition(fromStateId, toStateId)) {
      return; // Invalid transition — card snaps back
    }

    onTransition(result.draggableId, toStateId);
  };

  return (
    <DragDropContext onDragEnd={handleDragEnd}>
      <div className="flex gap-4 overflow-x-auto p-4">
        {states.map((state) => (
          <BoardColumn
            key={state.id}
            state={state}
            tasks={tasksByState(state.id)}
            onTaskClick={onTaskClick}
          />
        ))}
      </div>
    </DragDropContext>
  );
}
