import TaskCard from './TaskCard';

const COLUMNS = [
  { status: 'todo', label: 'To Do', color: 'bg-gray-100 border-gray-300' },
  { status: 'in_progress', label: 'In Progress', color: 'bg-blue-50 border-blue-200' },
  { status: 'done', label: 'Done', color: 'bg-green-50 border-green-200' },
];

export default function TaskBoard({ tasks, onTaskUpdated, onTaskDeleted }) {
  const byStatus = status => tasks.filter(t => t.status === status);

  return (
    <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
      {COLUMNS.map(col => (
        <div key={col.status} className={`border rounded-xl p-3 ${col.color}`}>
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-sm font-semibold text-gray-700">{col.label}</h3>
            <span className="text-xs bg-white border rounded-full px-2 py-0.5 text-gray-500">
              {byStatus(col.status).length}
            </span>
          </div>
          <div className="space-y-2">
            {byStatus(col.status).map(t => (
              <TaskCard
                key={t.id}
                task={t}
                onUpdated={onTaskUpdated}
                onDeleted={onTaskDeleted}
              />
            ))}
            {byStatus(col.status).length === 0 && (
              <p className="text-xs text-gray-400 text-center py-4">Empty</p>
            )}
          </div>
        </div>
      ))}
    </div>
  );
}
