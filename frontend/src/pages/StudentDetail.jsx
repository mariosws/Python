import { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import api from '../api/client';
import Navbar from '../components/Navbar';
import { useAuth } from '../auth/AuthContext';

const DEPARTMENTS = ['computer_science', 'data_science', 'mathematics', 'physics', 'engineering', 'business'];

export default function StudentDetail() {
  const { id } = useParams();
  const { user } = useAuth();
  const nav = useNavigate();
  const [student, setStudent] = useState(null);
  const [editing, setEditing] = useState(false);
  const [form, setForm] = useState({});
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const [showDelete, setShowDelete] = useState(false);

  useEffect(() => {
    if (user?.role !== 'admin') { nav('/me'); return; }
    fetchStudent();
  }, [id]);

  async function fetchStudent() {
    try {
      const { data } = await api.get(`/students/${id}`);
      setStudent(data);
      setForm(data);
    } catch {
      setError('Student not found.');
    }
  }

  const handleChange = e => setForm(f => ({ ...f, [e.target.name]: e.target.value }));

  async function handleSave(e) {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const payload = {
        ...form,
        gpa: parseFloat(form.gpa),
        user_id: form.user_id || null,
      };
      const { data } = await api.put(`/students/${id}`, payload);
      setStudent(data);
      setEditing(false);
    } catch (err) {
      const msg = err.response?.data?.detail;
      setError(typeof msg === 'string' ? msg : 'Update failed.');
    } finally {
      setLoading(false);
    }
  }

  async function handleDelete() {
    try {
      await api.delete(`/students/${id}`);
      nav('/dashboard');
    } catch {
      setError('Delete failed.');
    }
  }

  if (!student) return (
    <div className="min-h-screen bg-gray-50">
      <Navbar />
      <main className="max-w-2xl mx-auto px-4 py-8">
        <p className="text-gray-400">{error || 'Loading…'}</p>
      </main>
    </div>
  );

  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar />
      <main className="max-w-2xl mx-auto px-4 py-8">
        <div className="flex items-center justify-between mb-6">
          <div>
            <h2 className="text-2xl font-bold">{student.first_name} {student.last_name}</h2>
            <p className="text-gray-500 text-sm font-mono">{student.student_number}</p>
          </div>
          <div className="flex gap-2">
            {!editing && (
              <>
                <button onClick={() => setEditing(true)}
                  className="border px-3 py-1 rounded text-sm hover:bg-gray-50">Edit</button>
                <button onClick={() => setShowDelete(true)}
                  className="border border-red-300 text-red-600 px-3 py-1 rounded text-sm hover:bg-red-50">
                  Delete
                </button>
              </>
            )}
          </div>
        </div>

        {error && <p className="text-red-500 text-sm mb-4">{error}</p>}

        {editing ? (
          <form onSubmit={handleSave} className="bg-white rounded-xl shadow-sm p-6 space-y-4">
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="text-xs text-gray-500">First name</label>
                <input name="first_name" value={form.first_name || ''} onChange={handleChange}
                  className="w-full border rounded-lg px-3 py-2 text-sm mt-1" required />
              </div>
              <div>
                <label className="text-xs text-gray-500">Last name</label>
                <input name="last_name" value={form.last_name || ''} onChange={handleChange}
                  className="w-full border rounded-lg px-3 py-2 text-sm mt-1" required />
              </div>
            </div>
            <div>
              <label className="text-xs text-gray-500">Department</label>
              <select name="department" value={form.department || ''} onChange={handleChange}
                className="w-full border rounded-lg px-3 py-2 text-sm mt-1">
                {DEPARTMENTS.map(d => <option key={d} value={d}>{d.replace('_', ' ')}</option>)}
              </select>
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="text-xs text-gray-500">Year</label>
                <select name="year_of_study" value={form.year_of_study || ''} onChange={handleChange}
                  className="w-full border rounded-lg px-3 py-2 text-sm mt-1">
                  {['1','2','3','4'].map(y => <option key={y} value={y}>Year {y}</option>)}
                </select>
              </div>
              <div>
                <label className="text-xs text-gray-500">GPA</label>
                <input name="gpa" type="number" min="0" max="4" step="0.01" value={form.gpa ?? ''} onChange={handleChange}
                  className="w-full border rounded-lg px-3 py-2 text-sm mt-1" />
              </div>
            </div>
            <div>
              <label className="text-xs text-gray-500">Phone</label>
              <input name="phone" value={form.phone || ''} onChange={handleChange}
                className="w-full border rounded-lg px-3 py-2 text-sm mt-1" />
            </div>
            <div>
              <label className="text-xs text-gray-500">Address</label>
              <textarea name="address" value={form.address || ''} onChange={handleChange}
                className="w-full border rounded-lg px-3 py-2 text-sm mt-1" rows={2} />
            </div>
            <div className="flex gap-3">
              <button type="button" onClick={() => setEditing(false)}
                className="flex-1 border rounded-lg py-2 text-sm hover:bg-gray-50">Cancel</button>
              <button type="submit" disabled={loading}
                className="flex-1 bg-blue-600 text-white rounded-lg py-2 text-sm hover:bg-blue-700 disabled:opacity-50">
                {loading ? 'Saving…' : 'Save changes'}
              </button>
            </div>
          </form>
        ) : (
          <div className="bg-white rounded-xl shadow-sm p-6 grid grid-cols-2 gap-4 text-sm">
            {[
              ['Department', student.department?.replace('_', ' ')],
              ['Year', `Year ${student.year_of_study}`],
              ['GPA', student.gpa?.toFixed(2)],
              ['Status', student.is_active ? 'Active' : 'Inactive'],
              ['Phone', student.phone || '—'],
              ['Enrollment', student.enrollment_date || '—'],
              ['Linked user', student.user?.username || '—'],
            ].map(([label, value]) => (
              <div key={label}>
                <p className="text-xs text-gray-400">{label}</p>
                <p className="font-medium">{value}</p>
              </div>
            ))}
            {student.address && (
              <div className="col-span-2">
                <p className="text-xs text-gray-400">Address</p>
                <p className="font-medium">{student.address}</p>
              </div>
            )}
          </div>
        )}

        {showDelete && (
          <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50">
            <div className="bg-white rounded-xl shadow-xl p-6 w-80">
              <h3 className="font-bold mb-2">Confirm deletion</h3>
              <p className="text-sm text-gray-500 mb-4">
                Delete {student.first_name} {student.last_name}? This cannot be undone.
              </p>
              <div className="flex gap-3">
                <button onClick={() => setShowDelete(false)}
                  className="flex-1 border rounded-lg py-2 text-sm">Cancel</button>
                <button onClick={handleDelete}
                  className="flex-1 bg-red-600 text-white rounded-lg py-2 text-sm hover:bg-red-700">
                  Delete
                </button>
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
