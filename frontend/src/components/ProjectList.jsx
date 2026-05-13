import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import api from '../api/client';
import { useAuth } from '../auth/AuthContext';
import RoleGuard from '../auth/RoleGuard';

export default function ProjectList() {
  const { user } = useAuth();
  const nav = useNavigate();
  const [projects, setProjects] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [creating, setCreating] = useState(false);
  const [newProject, setNewProject] = useState({ name: '', description: '' });

  const fetchProjects = async () => {
    try {
      const { data } = await api.get('/projects?limit=100');
      setProjects(data.items);
    } catch {
      setError('Failed to load projects.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { fetchProjects(); }, []);

  const handleCreate = async e => {
    e.preventDefault();
    try {
      await api.post('/projects', newProject);
      setNewProject({ name: '', description: '' });
      setCreating(false);
      fetchProjects();
    } catch (err) {
      alert(err.response?.data?.detail ?? 'Failed to create project.');
    }
  };

  const handleDelete = async (id) => {
    if (!window.confirm('Delete this project?')) return;
    try {
      await api.delete(`/projects/${id}`);
      setProjects(ps => ps.filter(p => p.id !== id));
    } catch (err) {
      alert(err.response?.data?.detail ?? 'Failed to delete project.');
    }
  };

  if (loading) return <p className="text-gray-500 text-center mt-8">Loading projects…</p>;
  if (error) return <p className="text-red-500 text-center mt-8">{error}</p>;

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h2 className="text-xl font-semibold text-gray-800">Projects</h2>
        <RoleGuard roles={['admin', 'manager']}>
          <button
            onClick={() => setCreating(c => !c)}
            className="bg-blue-600 hover:bg-blue-700 text-white text-sm px-4 py-2 rounded-lg"
          >
            {creating ? 'Cancel' : '+ New Project'}
          </button>
        </RoleGuard>
      </div>

      {creating && (
        <form onSubmit={handleCreate} className="mb-6 bg-gray-50 border rounded-lg p-4 space-y-3">
          <input
            value={newProject.name} onChange={e => setNewProject(p => ({ ...p, name: e.target.value }))}
            placeholder="Project name" required
            className="w-full border rounded px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
          <input
            value={newProject.description} onChange={e => setNewProject(p => ({ ...p, description: e.target.value }))}
            placeholder="Description (optional)"
            className="w-full border rounded px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
          <button type="submit" className="bg-blue-600 text-white text-sm px-4 py-2 rounded hover:bg-blue-700">
            Create
          </button>
        </form>
      )}

      {projects.length === 0 ? (
        <p className="text-gray-400 text-center py-12">No projects yet.</p>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {projects.map(p => (
            <div key={p.id} className="bg-white border rounded-xl shadow-sm p-5 flex flex-col gap-3">
              <div>
                <h3 className="font-semibold text-gray-800 truncate">{p.name}</h3>
                {p.description && <p className="text-sm text-gray-500 mt-1 line-clamp-2">{p.description}</p>}
              </div>
              <div className="flex gap-2 mt-auto">
                <button
                  onClick={() => nav(`/projects/${p.id}`)}
                  className="flex-1 text-sm border border-blue-500 text-blue-600 rounded-lg py-1 hover:bg-blue-50"
                >
                  Open Board
                </button>
                <RoleGuard roles={['admin']}>
                  <button
                    onClick={() => handleDelete(p.id)}
                    className="text-sm border border-red-300 text-red-500 rounded-lg px-3 py-1 hover:bg-red-50"
                  >
                    Delete
                  </button>
                </RoleGuard>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
