import api from '../api/client';
import { useAuth } from '../auth/AuthContext';

const PRIORITY_BADGE = {
  high: 'bg-red-100 text-red-700',
  medium: 'bg-yellow-100 text-yellow-700',
  low: 'bg-green-100 text-green-700',
};

const NEXT_STATUS = {
  todo: 'in_progress',
  in_progress: 'done',
};

const NEXT_LABEL = {
  todo: 'Start →',
  in_progress: 'Complete ✓',
};

export default function TaskCard({ task, onUpdated, onDeleted }) {
  const { user } = useAuth();
  const isManagerOrAdmin = ['admin', 'manager'].includes(user?.role);

  const changeStatus = async newStatus => {
    try {
      const { data } = await api.patch(`/tasks/${task.id}/status`, { status: newStatus });
      onUpdated(data);
    } catch (err) {
      alert(err.response?.data?.detail ?? 'Status update failed.');
    }
  };

  const deleteTask = async () => {
    if (!window.confirm('Delete this task?')) return;
    try {
      await api.delete(`/tasks/${task.id}`);
      onDeleted(task.id);
    } catch (err) {
      alert(err.response?.data?.detail ?? 'Delete failed.');
    }
  };

  return (
    <div className="bg-white border rounded-lg shadow-sm p-3 space-y-2">
      <div className="flex justify-between items-start gap-2">
        <p className="text-sm font-medium text-gray-800 leading-tight">{task.title}</p>
        <span className={`text-xs font-medium px-2 py-0.5 rounded-full whitespace-nowrap ${PRIORITY_BADGE[task.priority]}`}>
          {task.priority}
        </span>
      </div>

      {task.description && (
        <p className="text-xs text-gray-500 line-clamp-2">{task.description}</p>
      )}

      {task.assignee && (
        <p className="text-xs text-gray-400">👤 {task.assignee.username}</p>
      )}

      <div className="flex gap-1 flex-wrap pt-1">
        {NEXT_STATUS[task.status] && (
          <button
            onClick={() => changeStatus(NEXT_STATUS[task.status])}
            className="text-xs border border-blue-400 text-blue-600 rounded px-2 py-0.5 hover:bg-blue-50"
          >
            {NEXT_LABEL[task.status]}
          </button>
        )}
        {task.status === 'done' && isManagerOrAdmin && (
          <button
            onClick={() => changeStatus('in_progress')}
            className="text-xs border border-orange-400 text-orange-600 rounded px-2 py-0.5 hover:bg-orange-50"
          >
            Reopen ↺
          </button>
        )}
        {isManagerOrAdmin && (
          <button
            onClick={deleteTask}
            className="text-xs border border-red-300 text-red-500 rounded px-2 py-0.5 hover:bg-red-50 ml-auto"
          >
            Delete
          </button>
        )}
      </div>
    </div>
  );
}
