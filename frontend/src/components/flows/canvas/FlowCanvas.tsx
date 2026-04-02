import { useCallback, useMemo } from "react";
import {
  ReactFlow,
  Background,
  Controls,
  MiniMap,
  useNodesState,
  useEdgesState,
  addEdge,
  type Connection,
  type Node,
  type Edge,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import { nodeTypes } from "./nodes/nodeTypes";
import TransitionEdge from "./edges/TransitionEdge";
import type { FlowDetail } from "../../../types/flow";

const edgeTypes = { transition: TransitionEdge };

interface FlowCanvasProps {
  flowDetail: FlowDetail;
  onSelectNode: (stateId: string | null) => void;
  onAddEdge: (from: string, to: string) => void;
  onNodeDragStop: (nodeId: string, x: number, y: number) => void;
}

export function FlowCanvas({ flowDetail, onSelectNode, onAddEdge, onNodeDragStop }: FlowCanvasProps) {
  const initialNodes: Node[] = useMemo(
    () =>
      flowDetail.states.map((s) => ({
        id: s.id,
        type: "stateNode",
        position: { x: s.position_x, y: s.position_y },
        data: {
          label: s.name,
          shape: s.shape,
          color: s.color,
          isStart: s.is_start,
          isEnd: s.is_end,
          onSelect: onSelectNode,
        },
      })),
    [flowDetail.states, onSelectNode]
  );

  const initialEdges: Edge[] = useMemo(
    () =>
      flowDetail.transitions.map((t) => ({
        id: t.id,
        source: t.from_state_id,
        target: t.to_state_id,
        type: "transition",
        label: t.label || undefined,
      })),
    [flowDetail.transitions]
  );

  const [nodes, setNodes, onNodesChange] = useNodesState(initialNodes);
  const [edges, setEdges, onEdgesChange] = useEdgesState(initialEdges);

  const onConnect = useCallback(
    (connection: Connection) => {
      if (connection.source && connection.target) {
        onAddEdge(connection.source, connection.target);
        setEdges((eds) => addEdge({ ...connection, type: "transition" }, eds));
      }
    },
    [onAddEdge, setEdges]
  );

  const handleNodeDragStop = useCallback(
    (_: unknown, node: Node) => {
      onNodeDragStop(node.id, node.position.x, node.position.y);
    },
    [onNodeDragStop]
  );

  return (
    <div className="h-full w-full">
      <ReactFlow
        nodes={nodes}
        edges={edges}
        onNodesChange={onNodesChange}
        onEdgesChange={onEdgesChange}
        onConnect={onConnect}
        onNodeDragStop={handleNodeDragStop}
        onPaneClick={() => onSelectNode(null)}
        nodeTypes={nodeTypes}
        edgeTypes={edgeTypes}
        fitView
        className="bg-gray-50"
      >
        <Background gap={16} size={1} color="#e5e7eb" />
        <Controls />
        <MiniMap />
      </ReactFlow>
    </div>
  );
}
