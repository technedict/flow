import { useState } from "react";
import { useTeams, useCreateTeam } from "../hooks/useTeams";
import { TeamCard } from "../components/teams/TeamCard";
import { CreateTeamModal } from "../components/teams/CreateTeamModal";

export default function TeamsPage() {
  const { data: teams, isLoading } = useTeams();
  const createTeam = useCreateTeam();
  const [showCreate, setShowCreate] = useState(false);

  const handleCreate = (name: string) => { createTeam.mutate(name, { onSuccess: () => setShowCreate(false) }); };

  if (isLoading) {
    return (<div className="flex min-h-screen items-center justify-center"><div className="h-8 w-8 animate-spin rounded-full border-4 border-blue-600 border-t-transparent" /></div>);
  }

  return (
    <div className="mx-auto max-w-4xl px-4 py-12">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-gray-900">Your teams</h1>
        <button onClick={() => setShowCreate(true)} className="rounded-md bg-blue-600 px-4 py-2 text-sm text-white hover:bg-blue-700">New team</button>
      </div>
      {teams && teams.length === 0 ? (
        <div className="mt-12 text-center"><p className="text-gray-500">No teams yet. Create your first one.</p></div>
      ) : (
        <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">{teams?.map((team) => (<TeamCard key={team.id} team={team} />))}</div>
      )}
      <CreateTeamModal open={showCreate} onClose={() => setShowCreate(false)} onSubmit={handleCreate} loading={createTeam.isPending} />
    </div>
  );
}
