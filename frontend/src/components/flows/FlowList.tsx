import { Link } from "react-router-dom";
import type { Flow } from "../../types/flow";

interface FlowListProps { flows: Flow[]; teamId: string; }

export function FlowList({ flows, teamId }: FlowListProps) {
  if (flows.length === 0) {
    return (<div className="mt-12 text-center"><p className="text-gray-500">No flows yet. Create your first one.</p></div>);
  }
  return (
    <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
      {flows.map((flow) => (
        <Link key={flow.id} to={`/teams/${teamId}/flows/${flow.id}/design`} className="block rounded-lg border border-gray-200 bg-white p-6 shadow-sm hover:shadow-md transition-shadow">
          <h3 className="text-lg font-semibold text-gray-900">{flow.name}</h3>
          {flow.description && <p className="mt-1 text-sm text-gray-500 line-clamp-2">{flow.description}</p>}
        </Link>
      ))}
    </div>
  );
}
