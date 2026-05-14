import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import api from '../api/client';
import Navbar from '../components/Navbar';
import { useAuth } from '../auth/AuthContext';

export default function AuditLog() {
  const { user } = useAuth();
  const nav = useNavigate();
  const [logs, setLogs] = useState([]);
  const [filters, setFilters] = useState({ entity_id: '', actor_user_id: '', action: '', skip: 0, limit: 50 });
  const [loading, setLoading] = useState(false);
  const [expanded, setExpanded] = useState(null);

  useEffect(() => {
    if (user?.role !== 'admin') { nav('/me'); return; }
    fetchLogs();
  }, [filters]);

  async function fetchLogs() {
    setLoading(true);
    try {
      const params = Object.fromEntries(
        Object.entries(filters).filter(([, v]) => v !== '' && v !== null)
      );
      const { data } = await api.get('/audit-logs', { params });
      setLogs(data.items);
    } finally {
      setLoading(false);
    }
  }

  const setFilter = (key, val) => setFilters(f => ({ ...f, [key]: val, skip: 0 }));

  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar />
      <main className="max-w-6xl mx-auto px-4 py-8">
        <h2 className="text-2xl font-bold mb-6">Audit Log</h2>

        <div className="bg-white rounded-xl shadow-sm p-4 mb-6 flex flex-wrap gap-3">
          <input placeholder="Entity ID" type="number" value={filters.entity_id}
            onChange={e => setFilter('entity_id', e.target.value)}
            className="border rounded-lg px-3 py-2 text-sm w-32" />
          <input placeholder="Actor user ID" type="number" value={filters.actor_user_id}
            onChange={e => setFilter('actor_user_id', e.target.value)}
            className="border rounded-lg px-3 py-2 text-sm w-36" />
          <select value={filters.action} onChange={e => setFilter('action', e.target.value)}
            className="border rounded-lg px-3 py-2 text-sm">
            <option value="">All actions</option>
            <option value="create">Create</option>
            <option value="update">Update</option>
            <option value="delete">Delete</option>
          </select>
        </div>

        <div className="bg-white rounded-xl shadow-sm overflow-hidden">
          <table className="w-full text-sm">
            <thead className="bg-gray-50 border-b">
              <tr>
                {['Time', 'Actor', 'Action', 'Entity', 'Changes'].map(h => (
                  <th key={h} className="px-4 py-3 text-left font-semibold text-gray-600">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr><td colSpan={5} className="text-center py-8 text-gray-400">Loading…</td></tr>
              ) : logs.length === 0 ? (
                <tr><td colSpan={5} className="text-center py-8 text-gray-400">No audit entries found.</td></tr>
              ) : logs.map(log => (
                <>
                  <tr key={log.id} className="border-b hover:bg-gray-50 cursor-pointer"
                    onClick={() => setExpanded(expanded === log.id ? null : log.id)}>
                    <td className="px-4 py-3 text-xs text-gray-500">
                      {new Date(log.created_at).toLocaleString()}
                    </td>
                    <td className="px-4 py-3">User #{log.actor_user_id ?? '?'}</td>
                    <td className="px-4 py-3">
                      <span className={`text-xs px-2 py-1 rounded-full font-medium ${
                        log.action === 'create' ? 'bg-green-100 text-green-700' :
                        log.action === 'delete' ? 'bg-red-100 text-red-700' :
                        'bg-yellow-100 text-yellow-700'
                      }`}>{log.action}</span>
                    </td>
                    <td className="px-4 py-3">{log.entity_type} #{log.entity_id}</td>
                    <td className="px-4 py-3 text-xs text-gray-400">
                      {Object.keys(log.changes || {}).length} field(s) — click to expand
                    </td>
                  </tr>
                  {expanded === log.id && (
                    <tr key={`${log.id}-exp`} className="bg-gray-50">
                      <td colSpan={5} className="px-6 py-3">
                        <pre className="text-xs bg-gray-100 rounded p-3 overflow-x-auto max-h-40">
                          {JSON.stringify(log.changes, null, 2)}
                        </pre>
                      </td>
                    </tr>
                  )}
                </>
              ))}
            </tbody>
          </table>
        </div>
      </main>
    </div>
  );
}
