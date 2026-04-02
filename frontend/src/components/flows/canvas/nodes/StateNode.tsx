import { memo } from "react";
import { Handle, Position, type NodeProps } from "@xyflow/react";

interface StateNodeData {
  label: string;
  shape: string;
  color: string;
  isStart: boolean;
  isEnd: boolean;
  onSelect: (id: string) => void;
  [key: string]: unknown;
}

const shapeStyles: Record<string, string> = {
  rectangle: "rounded-md",
  rounded_rectangle: "rounded-xl",
  diamond: "rotate-45 rounded-sm",
  parallelogram: "skew-x-[-12deg] rounded-md",
  circle: "rounded-full",
};

function StateNode({ id, data }: NodeProps) {
  const nodeData = data as StateNodeData;
  const shape = shapeStyles[nodeData.shape] || "rounded-md";
  const isDiamond = nodeData.shape === "diamond";

  return (
    <div
      className={`border-2 bg-white shadow-sm cursor-pointer hover:shadow-md transition-shadow ${shape}`}
      style={{ borderColor: nodeData.color, minWidth: isDiamond ? 80 : 120, minHeight: isDiamond ? 80 : 48 }}
      onClick={() => nodeData.onSelect(id)}
    >
      <div className={`flex items-center justify-center px-4 py-3 text-sm font-medium text-gray-900 ${isDiamond ? "-rotate-45" : ""} ${nodeData.shape === "parallelogram" ? "skew-x-[12deg]" : ""}`}>
        {nodeData.label}
      </div>
      <Handle type="target" position={Position.Left} className="!bg-gray-400 !w-2 !h-2" />
      <Handle type="source" position={Position.Right} className="!bg-gray-400 !w-2 !h-2" />
    </div>
  );
}

export default memo(StateNode);
