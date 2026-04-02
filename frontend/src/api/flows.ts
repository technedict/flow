import api from "./client";
import type { Flow, FlowDetail, FlowState, FlowTransition } from "../types/flow";

export async function createFlow(teamId: string, name: string, template?: string): Promise<Flow> {
  const { data } = await api.post<Flow>(`/teams/${teamId}/flows`, { name, template });
  return data;
}

export async function listFlows(teamId: string): Promise<Flow[]> {
  const { data } = await api.get<Flow[]>(`/teams/${teamId}/flows`);
  return data;
}

export async function getFlowDetail(flowId: string): Promise<FlowDetail> {
  const { data } = await api.get<FlowDetail>(`/flows/${flowId}`);
  return data;
}

export async function updateFlow(flowId: string, updates: { name?: string; description?: string; canvas_layout?: Record<string, unknown> }): Promise<Flow> {
  const { data } = await api.put<Flow>(`/flows/${flowId}`, updates);
  return data;
}

export async function addState(flowId: string, state: { name: string; shape: string; color: string; position_x: number; position_y: number; is_start: boolean; is_end: boolean }): Promise<FlowState> {
  const { data } = await api.post<FlowState>(`/flows/${flowId}/states`, state);
  return data;
}

export async function deleteState(flowId: string, stateId: string): Promise<void> {
  await api.delete(`/flows/${flowId}/states/${stateId}`);
}

export async function addTransition(flowId: string, transition: { from_state_id: string; to_state_id: string; label?: string }): Promise<FlowTransition> {
  const { data } = await api.post<FlowTransition>(`/flows/${flowId}/transitions`, transition);
  return data;
}

export async function cloneFlow(flowId: string): Promise<Flow> {
  const { data } = await api.post<Flow>(`/flows/${flowId}/clone`);
  return data;
}
