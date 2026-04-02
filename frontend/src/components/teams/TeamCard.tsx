import { Link } from "react-router-dom";
import type { Team } from "../../types";

interface TeamCardProps { team: Team; }

export function TeamCard({ team }: TeamCardProps) {
  return (
    <Link to={`/teams/${team.id}/flows`} className="block rounded-lg border border-gray-200 bg-white p-6 shadow-sm hover:shadow-md transition-shadow">
      <h3 className="text-lg font-semibold text-gray-900">{team.name}</h3>
      <p className="mt-1 text-sm text-gray-500">/{team.slug}</p>
    </Link>
  );
}
