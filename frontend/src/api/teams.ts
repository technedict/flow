import api from "./client";
import type { Team, TeamMember } from "../types";

export async function createTeam(name: string): Promise<Team> {
  const { data } = await api.post<Team>("/teams", { name });
  return data;
}

export async function listTeams(): Promise<Team[]> {
  const { data } = await api.get<Team[]>("/teams");
  return data;
}

export async function getTeam(teamId: string): Promise<Team> {
  const { data } = await api.get<Team>(`/teams/${teamId}`);
  return data;
}

export async function listMembers(teamId: string): Promise<TeamMember[]> {
  const { data } = await api.get<TeamMember[]>(`/teams/${teamId}/members`);
  return data;
}

export async function inviteMember(
  teamId: string,
  email: string
): Promise<void> {
  await api.post(`/teams/${teamId}/invite`, { email });
}

export async function updateMemberRole(
  teamId: string,
  userId: string,
  role: string
): Promise<void> {
  await api.patch(`/teams/${teamId}/members/${userId}`, { role });
}
