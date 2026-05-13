import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import api from '../api/client';
import { useAuth } from '../auth/AuthContext';
import Navbar from '../components/Navbar';
import TaskBoard from '../components/TaskBoard';
import CreateTaskModal from '../components/CreateTaskModal';
import RoleGuard from '../auth/RoleGuard';

export default function ProjectDetail() {
  const { id } = useParams();
  const { user } = useAuth();
  const [project, setProject] = useState(null);
  const [tasks, setTasks] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [showModal, setShowModal] = useState(false);

  const fetchData = async () => {
    setLoading(true);
    try {
      const [projRes, tasksRes] = await Promise.all([
        api.get(`/projects/${id}`),
        api.get(`/tasks?project_id=${id}&limit=100`),
      ]);
      setProject(projRes.data);
      setTasks(tasksRes.data.items);
    } catch {
      setError('Failed to load project data.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchData(); }, [id]);

  const handleTaskUpdated = updated => {
    setTasks(ts => ts.map(t => t.id === updated.id ? updated : t));
  };

  const handleTaskDeleted = deletedId => {
    setTasks(ts => ts.filter(t => t.id !== deletedId));
  };

  const handleTaskCreated = newTask => {
    setTasks(ts => [...ts, newTask]);
  };

  if (loading) return <div className="min-h-screen bg-gray-50"><Navbar /><p className="text-center mt-16 text-gray-400">Loading…</p></div>;
  if (error) return <div className="min-h-screen bg-gray-50"><Navbar /><p className="text-center mt-16 text-red-500">{error}</p></div>;

  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar />
      <main className="max-w-6xl mx-auto px-4 py-8">
        <div className="flex items-center justify-between mb-6">
          <div>
            <Link to="/dashboard" className="text-sm text-blue-500 hover:underline">← Dashboard</Link>
            <h1 className="text-2xl font-bold text-gray-800 mt-1">{project?.name}</h1>
            {project?.description && <p className="text-sm text-gray-500 mt-0.5">{project.description}</p>}
          </div>
          <RoleGuard roles={['admin', 'manager']}>
            <button
              onClick={() => setShowModal(true)}
              className="bg-blue-600 hover:bg-blue-700 text-white text-sm px-4 py-2 rounded-lg"
            >
              + New Task
            </button>
          </RoleGuard>
        </div>

        {tasks.length === 0 ? (
          <div className="text-center py-16 text-gray-400">
            <p className="text-lg">No tasks yet.</p>
            <RoleGuard roles={['admin', 'manager']}>
              <p className="text-sm mt-1">Click "+ New Task" to add one.</p>
            </RoleGuard>
          </div>
        ) : (
          <TaskBoard
            tasks={tasks}
            onTaskUpdated={handleTaskUpdated}
            onTaskDeleted={handleTaskDeleted}
          />
        )}
      </main>

      {showModal && (
        <CreateTaskModal
          projectId={Number(id)}
          onClose={() => setShowModal(false)}
          onCreated={handleTaskCreated}
        />
      )}
    </div>
  );
}
