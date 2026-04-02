import api from "./client";
import type { Task, TaskHistory } from "../types/task";

export async function createTask(flowId: string, data: { title: string; description?: string; priority?: string; due_date?: string; assigned_to?: string }): Promise<Task> {
  const { data: task } = await api.post<Task>(`/flows/${flowId}/tasks`, data);
  return task;
}

export async function listTasks(flowId: string, filters?: { state?: string; assigned_to?: string; priority?: string }): Promise<Task[]> {
  const params = new URLSearchParams();
  if (filters?.state) params.set("state", filters.state);
  if (filters?.assigned_to) params.set("assigned_to", filters.assigned_to);
  if (filters?.priority) params.set("priority", filters.priority);
  const { data } = await api.get<Task[]>(`/flows/${flowId}/tasks?${params}`);
  return data;
}

export async function getTask(taskId: string): Promise<Task> {
  const { data } = await api.get<Task>(`/tasks/${taskId}`);
  return data;
}

export async function updateTask(taskId: string, updates: { title?: string; description?: string; priority?: string; due_date?: string }): Promise<Task> {
  const { data } = await api.patch<Task>(`/tasks/${taskId}`, updates);
  return data;
}

export async function transitionTask(taskId: string, toStateId: string, comment?: string): Promise<Task> {
  const { data } = await api.post<Task>(`/tasks/${taskId}/transition`, { to_state_id: toStateId, comment });
  return data;
}

export async function assignTask(taskId: string, userId: string): Promise<Task> {
  const { data } = await api.post<Task>(`/tasks/${taskId}/assign`, { user_id: userId });
  return data;
}

export async function claimTask(taskId: string): Promise<Task> {
  const { data } = await api.post<Task>(`/tasks/${taskId}/claim`);
  return data;
}

export async function getTaskHistory(taskId: string): Promise<TaskHistory[]> {
  const { data } = await api.get<TaskHistory[]>(`/tasks/${taskId}/history`);
  return data;
}
