import { useState } from "react";
import { useParams } from "react-router-dom";
import { useFlows, useCreateFlow } from "../hooks/useFlows";
import { FlowList } from "../components/flows/FlowList";
import { CreateFlowModal } from "../components/flows/CreateFlowModal";

export default function TeamDashboardPage() {
  const { teamId } = useParams<{ teamId: string }>();
  const { data: flows, isLoading } = useFlows(teamId!);
  const createFlow = useCreateFlow(teamId!);
  const [showCreate, setShowCreate] = useState(false);

  const handleCreate = (name: string, template?: string) => {
    createFlow.mutate({ name, template }, { onSuccess: () => setShowCreate(false) });
  };

  if (isLoading) {
    return (<div className="flex items-center justify-center py-20"><div className="h-8 w-8 animate-spin rounded-full border-4 border-blue-600 border-t-transparent" /></div>);
  }

  return (
    <div className="mx-auto max-w-4xl px-4 py-12">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-gray-900">Flows</h1>
        <button onClick={() => setShowCreate(true)} className="rounded-md bg-blue-600 px-4 py-2 text-sm text-white hover:bg-blue-700">New flow</button>
      </div>
      <FlowList flows={flows || []} teamId={teamId!} />
      <CreateFlowModal open={showCreate} onClose={() => setShowCreate(false)} onSubmit={handleCreate} loading={createFlow.isPending} />
    </div>
  );
}
