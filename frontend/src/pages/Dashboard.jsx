import { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import api from '../api/client';
import Navbar from '../components/Navbar';
import { useAuth } from '../auth/AuthContext';

const DEPARTMENTS = ['', 'computer_science', 'data_science', 'mathematics', 'physics', 'engineering', 'business'];
const YEARS = ['', '1', '2', '3', '4'];

export default function Dashboard() {
  const { user } = useAuth();
  const nav = useNavigate();
  const [students, setStudents] = useState([]);
  const [total, setTotal] = useState(0);
  const [filters, setFilters] = useState({
    department: '', year_of_study: '', min_gpa: '', max_gpa: '',
    search: '', is_active: '', sort_by: '', order: 'asc', skip: 0, limit: 20,
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [showCreate, setShowCreate] = useState(false);

  useEffect(() => {
    if (user?.role !== 'admin') { nav('/me'); return; }
    fetchStudents();
  }, [filters]);

  async function fetchStudents() {
    setLoading(true);
    setError('');
    try {
      const params = Object.fromEntries(
        Object.entries(filters).filter(([, v]) => v !== '' && v !== null)
      );
      const { data } = await api.get('/students', { params });
      setStudents(data.items);
      setTotal(data.total);
    } catch {
      setError('Failed to load students.');
    } finally {
      setLoading(false);
    }
  }

  const setFilter = (key, val) => setFilters(f => ({ ...f, [key]: val, skip: 0 }));

  const totalPages = Math.ceil(total / filters.limit);
  const currentPage = Math.floor(filters.skip / filters.limit) + 1;

  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar />
      <main className="max-w-7xl mx-auto px-4 py-8">
        <div className="flex items-center justify-between mb-6">
          <h2 className="text-2xl font-bold text-gray-800">Students ({total})</h2>
          <button
            onClick={() => setShowCreate(true)}
            className="bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700 text-sm"
          >
            + New Student
          </button>
        </div>

        {/* Filters */}
        <div className="bg-white rounded-xl shadow-sm p-4 mb-6 grid grid-cols-2 md:grid-cols-4 gap-3">
          <input
            placeholder="Search name / student #"
            value={filters.search}
            onChange={e => setFilter('search', e.target.value)}
            className="border rounded-lg px-3 py-2 text-sm col-span-2 md:col-span-1"
          />
          <select value={filters.department} onChange={e => setFilter('department', e.target.value)}
            className="border rounded-lg px-3 py-2 text-sm">
            {DEPARTMENTS.map(d => <option key={d} value={d}>{d || 'All departments'}</option>)}
          </select>
          <select value={filters.year_of_study} onChange={e => setFilter('year_of_study', e.target.value)}
            className="border rounded-lg px-3 py-2 text-sm">
            {YEARS.map(y => <option key={y} value={y}>{y ? `Year ${y}` : 'All years'}</option>)}
          </select>
          <select value={filters.is_active} onChange={e => setFilter('is_active', e.target.value)}
            className="border rounded-lg px-3 py-2 text-sm">
            <option value="">Active & inactive</option>
            <option value="true">Active only</option>
            <option value="false">Inactive only</option>
          </select>
          <input placeholder="Min GPA" type="number" min="0" max="4" step="0.1"
            value={filters.min_gpa} onChange={e => setFilter('min_gpa', e.target.value)}
            className="border rounded-lg px-3 py-2 text-sm" />
          <input placeholder="Max GPA" type="number" min="0" max="4" step="0.1"
            value={filters.max_gpa} onChange={e => setFilter('max_gpa', e.target.value)}
            className="border rounded-lg px-3 py-2 text-sm" />
          <div className="flex gap-2">
            <select value={filters.sort_by} onChange={e => setFilter('sort_by', e.target.value)}
              className="border rounded-lg px-3 py-2 text-sm flex-1">
              <option value="">Sort by…</option>
              <option value="gpa">GPA</option>
              <option value="last_name">Last name</option>
              <option value="enrollment_date">Enrollment date</option>
            </select>
            <select value={filters.order} onChange={e => setFilter('order', e.target.value)}
              className="border rounded-lg px-3 py-2 text-sm">
              <option value="asc">Asc</option>
              <option value="desc">Desc</option>
            </select>
          </div>
        </div>

        {error && <p className="text-red-500 mb-4">{error}</p>}

        {/* Table */}
        <div className="bg-white rounded-xl shadow-sm overflow-hidden">
          <table className="w-full text-sm">
            <thead className="bg-gray-50 border-b">
              <tr>
                {['#', 'Name', 'Dept', 'Year', 'GPA', 'Status', 'Actions'].map(h => (
                  <th key={h} className="px-4 py-3 text-left font-semibold text-gray-600">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr><td colSpan={7} className="text-center py-8 text-gray-400">Loading…</td></tr>
              ) : students.length === 0 ? (
                <tr><td colSpan={7} className="text-center py-8 text-gray-400">No students found.</td></tr>
              ) : students.map(s => (
                <tr key={s.id} className="border-b hover:bg-gray-50">
                  <td className="px-4 py-3 font-mono text-xs text-gray-500">{s.student_number}</td>
                  <td className="px-4 py-3 font-medium">{s.first_name} {s.last_name}</td>
                  <td className="px-4 py-3 text-gray-600">{s.department.replace('_', ' ')}</td>
                  <td className="px-4 py-3">Yr {s.year_of_study}</td>
                  <td className="px-4 py-3">
                    <span className={`font-semibold ${s.gpa >= 3.5 ? 'text-green-600' : s.gpa >= 2.5 ? 'text-yellow-600' : 'text-red-600'}`}>
                      {s.gpa.toFixed(2)}
                    </span>
                  </td>
                  <td className="px-4 py-3">
                    <span className={`text-xs px-2 py-1 rounded-full ${s.is_active ? 'bg-green-100 text-green-700' : 'bg-gray-100 text-gray-500'}`}>
                      {s.is_active ? 'Active' : 'Inactive'}
                    </span>
                  </td>
                  <td className="px-4 py-3">
                    <Link to={`/students/${s.id}`} className="text-blue-600 hover:underline text-xs">View</Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {/* Pagination */}
        {totalPages > 1 && (
          <div className="flex items-center justify-between mt-4">
            <p className="text-sm text-gray-500">Page {currentPage} of {totalPages}</p>
            <div className="flex gap-2">
              <button disabled={filters.skip === 0} onClick={() => setFilters(f => ({ ...f, skip: Math.max(0, f.skip - f.limit) }))}
                className="px-3 py-1 border rounded disabled:opacity-40 text-sm hover:bg-gray-50">Prev</button>
              <button disabled={filters.skip + filters.limit >= total} onClick={() => setFilters(f => ({ ...f, skip: f.skip + f.limit }))}
                className="px-3 py-1 border rounded disabled:opacity-40 text-sm hover:bg-gray-50">Next</button>
            </div>
          </div>
        )}
      </main>

      {showCreate && <CreateStudentModal onClose={() => setShowCreate(false)} onCreated={fetchStudents} />}
    </div>
  );
}

function CreateStudentModal({ onClose, onCreated }) {
  const [form, setForm] = useState({
    first_name: '', last_name: '', student_number: '', department: 'computer_science',
    year_of_study: '1', gpa: 0, enrollment_date: '', phone: '', address: '',
  });
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleChange = e => setForm(f => ({ ...f, [e.target.name]: e.target.value }));

  const handleSubmit = async e => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const payload = { ...form, gpa: parseFloat(form.gpa) || 0 };
      if (!payload.enrollment_date) delete payload.enrollment_date;
      if (!payload.phone) delete payload.phone;
      if (!payload.address) delete payload.address;
      await api.post('/students', payload);
      onCreated();
      onClose();
    } catch (err) {
      const msg = err.response?.data?.detail;
      setError(typeof msg === 'string' ? msg : 'Failed to create student.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50 p-4">
      <div className="bg-white rounded-xl shadow-xl w-full max-w-lg max-h-screen overflow-y-auto p-6">
        <h3 className="text-lg font-bold mb-4">New Student</h3>
        {error && <p className="text-red-500 text-sm mb-3">{error}</p>}
        <form onSubmit={handleSubmit} className="space-y-3">
          <div className="grid grid-cols-2 gap-3">
            <input name="first_name" placeholder="First name" required value={form.first_name} onChange={handleChange}
              className="border rounded-lg px-3 py-2 text-sm" />
            <input name="last_name" placeholder="Last name" required value={form.last_name} onChange={handleChange}
              className="border rounded-lg px-3 py-2 text-sm" />
          </div>
          <input name="student_number" placeholder="Student number (e.g. ST2026001)" required value={form.student_number} onChange={handleChange}
            className="w-full border rounded-lg px-3 py-2 text-sm" />
          <div className="grid grid-cols-2 gap-3">
            <select name="department" value={form.department} onChange={handleChange}
              className="border rounded-lg px-3 py-2 text-sm">
              {DEPARTMENTS.filter(Boolean).map(d => <option key={d} value={d}>{d.replace('_', ' ')}</option>)}
            </select>
            <select name="year_of_study" value={form.year_of_study} onChange={handleChange}
              className="border rounded-lg px-3 py-2 text-sm">
              {['1','2','3','4'].map(y => <option key={y} value={y}>Year {y}</option>)}
            </select>
          </div>
          <input name="gpa" type="number" min="0" max="4" step="0.01" placeholder="GPA (0-4)" value={form.gpa} onChange={handleChange}
            className="w-full border rounded-lg px-3 py-2 text-sm" />
          <input name="enrollment_date" type="date" value={form.enrollment_date} onChange={handleChange}
            className="w-full border rounded-lg px-3 py-2 text-sm" />
          <input name="phone" placeholder="Phone (optional)" value={form.phone} onChange={handleChange}
            className="w-full border rounded-lg px-3 py-2 text-sm" />
          <textarea name="address" placeholder="Address (optional)" value={form.address} onChange={handleChange}
            className="w-full border rounded-lg px-3 py-2 text-sm" rows={2} />
          <div className="flex gap-3 pt-2">
            <button type="button" onClick={onClose}
              className="flex-1 border rounded-lg py-2 text-sm hover:bg-gray-50">Cancel</button>
            <button type="submit" disabled={loading}
              className="flex-1 bg-blue-600 text-white rounded-lg py-2 text-sm hover:bg-blue-700 disabled:opacity-50">
              {loading ? 'Creating…' : 'Create'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
