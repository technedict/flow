import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { listFlows, createFlow, getFlowDetail, updateFlow, addState, deleteState, addTransition, cloneFlow } from "../api/flows";

export function useFlows(teamId: string) {
  return useQuery({ queryKey: ["teams", teamId, "flows"], queryFn: () => listFlows(teamId), enabled: !!teamId });
}

export function useFlowDetail(flowId: string) {
  return useQuery({ queryKey: ["flows", flowId], queryFn: () => getFlowDetail(flowId), enabled: !!flowId });
}

export function useCreateFlow(teamId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ name, template }: { name: string; template?: string }) => createFlow(teamId, name, template),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["teams", teamId, "flows"] }),
  });
}

export function useUpdateFlow(flowId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (updates: { name?: string; description?: string; canvas_layout?: Record<string, unknown> }) => updateFlow(flowId, updates),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["flows", flowId] }),
  });
}

export function useAddState(flowId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (state: Parameters<typeof addState>[1]) => addState(flowId, state),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["flows", flowId] }),
  });
}

export function useDeleteState(flowId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (stateId: string) => deleteState(flowId, stateId),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["flows", flowId] }),
  });
}

export function useAddTransition(flowId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (t: { from_state_id: string; to_state_id: string; label?: string }) => addTransition(flowId, t),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["flows", flowId] }),
  });
}

export function useCloneFlow() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (flowId: string) => cloneFlow(flowId),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["teams"] }),
  });
}
