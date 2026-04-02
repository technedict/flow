export interface FlowState {
  id: string;
  flow_id: string;
  name: string;
  shape: "rectangle" | "rounded_rectangle" | "diamond" | "parallelogram" | "circle";
  color: string;
  position_x: number;
  position_y: number;
  is_start: boolean;
  is_end: boolean;
}

export interface FlowTransition {
  id: string;
  flow_id: string;
  from_state_id: string;
  to_state_id: string;
  label: string | null;
  condition: Record<string, unknown>;
}

export interface Flow {
  id: string;
  team_id: string;
  name: string;
  description: string | null;
  is_template: boolean;
  created_by: string;
  created_at: string;
}

export interface FlowDetail extends Flow {
  canvas_layout: Record<string, unknown>;
  states: FlowState[];
  transitions: FlowTransition[];
}
