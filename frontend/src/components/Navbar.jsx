import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../auth/AuthContext';

const ROLE_COLOR = {
  admin: 'bg-red-100 text-red-700',
  student: 'bg-green-100 text-green-700',
};

export default function Navbar() {
  const { user, logout } = useAuth();
  const nav = useNavigate();
  const isAdmin = user?.role === 'admin';

  const handleLogout = () => { logout(); nav('/login'); };

  return (
    <nav className="bg-white border-b shadow-sm px-6 py-3 flex items-center justify-between">
      <div className="flex items-center gap-6">
        <Link to={isAdmin ? '/dashboard' : '/me'} className="text-xl font-bold text-blue-700 hover:text-blue-800">
          StudentMgmt
        </Link>
        {isAdmin && (
          <>
            <Link to="/dashboard" className="text-sm text-gray-600 hover:text-blue-600">Students</Link>
            <Link to="/audit" className="text-sm text-gray-600 hover:text-blue-600">Audit Log</Link>
          </>
        )}
        {user && (
          <Link to="/me" className="text-sm text-gray-600 hover:text-blue-600">My Profile</Link>
        )}
      </div>
      {user && (
        <div className="flex items-center gap-3">
          <span className="text-sm text-gray-600">{user.username}</span>
          <span className={`text-xs font-medium px-2 py-1 rounded-full ${ROLE_COLOR[user.role] ?? 'bg-gray-100 text-gray-700'}`}>
            {user.role}
          </span>
          <button
            onClick={handleLogout}
            className="text-sm text-gray-500 hover:text-red-600 border rounded px-3 py-1 hover:border-red-300"
          >
            Logout
          </button>
        </div>
      )}
    </nav>
  );
}
