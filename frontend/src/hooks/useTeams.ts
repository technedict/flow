import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { listTeams, createTeam, listMembers, inviteMember } from "../api/teams";

export function useTeams() {
  return useQuery({ queryKey: ["teams"], queryFn: listTeams });
}

export function useCreateTeam() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (name: string) => createTeam(name),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["teams"] }),
  });
}

export function useMembers(teamId: string) {
  return useQuery({
    queryKey: ["teams", teamId, "members"],
    queryFn: () => listMembers(teamId),
    enabled: !!teamId,
  });
}

export function useInviteMember(teamId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (email: string) => inviteMember(teamId, email),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["teams", teamId, "members"] }),
  });
}
