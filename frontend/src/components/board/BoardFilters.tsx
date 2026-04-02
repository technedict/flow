interface BoardFiltersProps {
  priority: string;
  onPriorityChange: (value: string) => void;
}

export function BoardFilters({ priority, onPriorityChange }: BoardFiltersProps) {
  return (
    <div className="flex items-center gap-3">
      <select
        value={priority}
        onChange={(e) => onPriorityChange(e.target.value)}
        className="rounded-md border border-gray-300 px-2 py-1 text-sm focus:border-blue-500 focus:outline-none"
      >
        <option value="">All priorities</option>
        <option value="low">Low</option>
        <option value="medium">Medium</option>
        <option value="high">High</option>
        <option value="urgent">Urgent</option>
      </select>
    </div>
  );
}
