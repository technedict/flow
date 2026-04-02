import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { listTasks, createTask, transitionTask, assignTask, claimTask, updateTask, getTask, getTaskHistory } from "../api/tasks";

export function useTasks(flowId: string, filters?: { state?: string; assigned_to?: string; priority?: string }) {
  return useQuery({
    queryKey: ["flows", flowId, "tasks", filters],
    queryFn: () => listTasks(flowId, filters),
    enabled: !!flowId,
  });
}

export function useTask(taskId: string) {
  return useQuery({
    queryKey: ["tasks", taskId],
    queryFn: () => getTask(taskId),
    enabled: !!taskId,
  });
}

export function useTaskHistory(taskId: string) {
  return useQuery({
    queryKey: ["tasks", taskId, "history"],
    queryFn: () => getTaskHistory(taskId),
    enabled: !!taskId,
  });
}

export function useCreateTask(flowId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (data: Parameters<typeof createTask>[1]) => createTask(flowId, data),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["flows", flowId, "tasks"] }),
  });
}

export function useTransitionTask(flowId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ taskId, toStateId, comment }: { taskId: string; toStateId: string; comment?: string }) =>
      transitionTask(taskId, toStateId, comment),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["flows", flowId, "tasks"] }),
  });
}

export function useAssignTask(flowId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ taskId, userId }: { taskId: string; userId: string }) => assignTask(taskId, userId),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["flows", flowId, "tasks"] }),
  });
}

export function useClaimTask(flowId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (taskId: string) => claimTask(taskId),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["flows", flowId, "tasks"] }),
  });
}

export function useUpdateTask(flowId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ taskId, updates }: { taskId: string; updates: Parameters<typeof updateTask>[1] }) =>
      updateTask(taskId, updates),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["flows", flowId, "tasks"] }),
  });
}
