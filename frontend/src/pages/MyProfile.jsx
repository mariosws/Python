import { useEffect, useState } from 'react';
import api from '../api/client';
import Navbar from '../components/Navbar';
import { useAuth } from '../auth/AuthContext';

export default function MyProfile() {
  const { user } = useAuth();
  const isStudent = user?.role === 'student';
  const [profile, setProfile] = useState(null);
  const [form, setForm] = useState({ phone: '', address: '' });
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [loading, setLoading] = useState(false);

  useEffect(() => { fetchProfile(); }, []);

  async function fetchProfile() {
    try {
      const { data } = await api.get('/students/me');
      setProfile(data);
      setForm({ phone: data.phone || '', address: data.address || '' });
    } catch {
      setProfile(null);
    }
  }

  async function handleSave(e) {
    e.preventDefault();
    setError('');
    setSuccess('');
    setLoading(true);
    try {
      const payload = {};
      if (form.phone !== (profile?.phone || '')) payload.phone = form.phone || null;
      if (form.address !== (profile?.address || '')) payload.address = form.address || null;
      if (Object.keys(payload).length === 0) {
        setSuccess('No changes to save.');
        setLoading(false);
        return;
      }
      const { data } = await api.patch('/students/me', payload);
      setProfile(data);
      setSuccess('Profile updated.');
    } catch (err) {
      const msg = err.response?.data?.detail;
      setError(typeof msg === 'string' ? msg : 'Update failed.');
    } finally {
      setLoading(false);
    }
  }

  const Field = ({ label, value, editable, name }) => (
    <div>
      <p className="text-xs text-gray-400 mb-1">{label}</p>
      {editable && isStudent ? (
        <input
          name={name}
          value={form[name] ?? ''}
          onChange={e => setForm(f => ({ ...f, [name]: e.target.value }))}
          className="w-full border rounded-lg px-3 py-2 text-sm"
          placeholder={`Enter ${label.toLowerCase()}`}
        />
      ) : (
        <p className="font-medium text-sm">{value || '—'}</p>
      )}
    </div>
  );

  return (
    <div className="min-h-screen bg-gray-50">
      <Navbar />
      <main className="max-w-xl mx-auto px-4 py-8">
        <h2 className="text-2xl font-bold mb-1">My Profile</h2>
        <p className="text-gray-500 text-sm mb-6">
          {isStudent
            ? 'You can edit phone and address. All other fields are managed by admins.'
            : 'Admin view — no linked student profile editing here.'}
        </p>

        {profile === null && !isStudent && (
          <div className="bg-white rounded-xl shadow-sm p-6 text-gray-500 text-sm">
            No student profile is linked to your account.
          </div>
        )}

        {profile === null && isStudent && (
          <div className="bg-white rounded-xl shadow-sm p-6 text-gray-500 text-sm">
            No student profile linked yet. Ask an admin to create one for you.
          </div>
        )}

        {profile && (
          <form onSubmit={handleSave} className="bg-white rounded-xl shadow-sm p-6 space-y-4">
            {error && <p className="text-red-500 text-sm">{error}</p>}
            {success && <p className="text-green-600 text-sm">{success}</p>}

            <div className="grid grid-cols-2 gap-4">
              <Field label="First name" value={profile.first_name} />
              <Field label="Last name" value={profile.last_name} />
              <Field label="Student #" value={profile.student_number} />
              <Field label="Department" value={profile.department?.replace('_', ' ')} />
              <Field label="Year" value={`Year ${profile.year_of_study}`} />
              <Field label="GPA" value={profile.gpa?.toFixed(2)} />
              <Field label="Enrollment date" value={profile.enrollment_date} />
              <Field label="Status" value={profile.is_active ? 'Active' : 'Inactive'} />
            </div>

            <div className="border-t pt-4 space-y-4">
              <p className="text-xs font-semibold text-gray-500 uppercase tracking-wide">
                {isStudent ? 'Editable fields' : 'Contact info'}
              </p>
              <Field label="Phone" value={profile.phone} editable name="phone" />
              <Field label="Address" value={profile.address} editable name="address" />
            </div>

            {isStudent && (
              <button
                type="submit" disabled={loading}
                className="w-full bg-blue-600 text-white rounded-lg py-2 text-sm hover:bg-blue-700 disabled:opacity-50"
              >
                {loading ? 'Saving…' : 'Save changes'}
              </button>
            )}
          </form>
        )}
      </main>
    </div>
  );
}
