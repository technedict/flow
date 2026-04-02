import { useState, useCallback } from "react";
import { useParams, Link } from "react-router-dom";
import { useFlowDetail, useAddState, useDeleteState, useAddTransition, useUpdateFlow } from "../hooks/useFlows";
import { FlowCanvas } from "../components/flows/canvas/FlowCanvas";
import { StateConfigPanel } from "../components/flows/canvas/panels/StateConfigPanel";
import type { FlowState } from "../types/flow";

const SHAPES = [
  { value: "rounded_rectangle", label: "Start/End", color: "#10B981" },
  { value: "rectangle", label: "Process", color: "#3B82F6" },
  { value: "diamond", label: "Decision", color: "#8B5CF6" },
  { value: "parallelogram", label: "I/O", color: "#F59E0B" },
  { value: "circle", label: "Milestone", color: "#6B7280" },
] as const;

export default function FlowDesignerPage() {
  const { teamId, flowId } = useParams<{ teamId: string; flowId: string }>();
  const { data: flowDetail, isLoading } = useFlowDetail(flowId!);
  const addState = useAddState(flowId!);
  const deleteState = useDeleteState(flowId!);
  const addTransition = useAddTransition(flowId!);
  const updateFlow = useUpdateFlow(flowId!);
  const [selectedStateId, setSelectedStateId] = useState<string | null>(null);

  const selectedState: FlowState | undefined = flowDetail?.states.find((s) => s.id === selectedStateId);

  const handleAddNode = (shape: string, color: string) => {
    addState.mutate({
      name: "New State",
      shape,
      color,
      position_x: 300 + Math.random() * 200,
      position_y: 200 + Math.random() * 100,
      is_start: false,
      is_end: false,
    });
  };

  const handleAddEdge = useCallback((from: string, to: string) => {
    addTransition.mutate({ from_state_id: from, to_state_id: to });
  }, [addTransition]);

  const handleNodeDragStop = useCallback((_nodeId: string, _x: number, _y: number) => {
    // Position updates will be saved with canvas_layout in a future enhancement
  }, []);

  const handleDeleteState = (stateId: string) => {
    deleteState.mutate(stateId);
    setSelectedStateId(null);
  };

  if (isLoading || !flowDetail) {
    return (<div className="flex items-center justify-center py-20"><div className="h-8 w-8 animate-spin rounded-full border-4 border-blue-600 border-t-transparent" /></div>);
  }

  return (
    <div className="flex h-[calc(100vh-56px)] flex-col">
      <div className="flex items-center gap-2 border-b border-gray-200 bg-white px-4 py-2">
        <Link to={`/teams/${teamId}/flows`} className="text-sm text-gray-500 hover:text-gray-700">&larr; Back</Link>
        <span className="text-sm text-gray-300">|</span>
        <span className="text-sm font-medium text-gray-900">{flowDetail.name}</span>
        <div className="ml-auto flex items-center gap-1">
          {SHAPES.map((s) => (
            <button key={s.value} onClick={() => handleAddNode(s.value, s.color)} className="rounded px-2 py-1 text-xs text-gray-600 hover:bg-gray-100" title={`Add ${s.label}`}>
              + {s.label}
            </button>
          ))}
        </div>
      </div>
      <div className="relative flex-1">
        <FlowCanvas flowDetail={flowDetail} onSelectNode={setSelectedStateId} onAddEdge={handleAddEdge} onNodeDragStop={handleNodeDragStop} />
        {selectedState && (
          <StateConfigPanel state={selectedState} onClose={() => setSelectedStateId(null)} onDelete={handleDeleteState} />
        )}
      </div>
    </div>
  );
}
