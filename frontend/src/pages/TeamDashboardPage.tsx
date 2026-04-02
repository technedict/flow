import { useParams, Link } from "react-router-dom";

export default function TeamDashboardPage() {
  const { teamId } = useParams<{ teamId: string }>();
  return (
    <div className="mx-auto max-w-4xl px-4 py-12">
      <Link to="/teams" className="text-sm text-blue-600 hover:underline">&larr; Back to teams</Link>
      <h1 className="mt-4 text-2xl font-bold text-gray-900">Flows</h1>
      <p className="mt-4 text-gray-500">No flows yet. Flow designer coming in Plan 2.</p>
    </div>
  );
}
