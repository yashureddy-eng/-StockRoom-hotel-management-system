import { useEffect, useState } from 'react';
import { authAPI } from '../api/index';
import { roleLabels } from '../utils/routes';

const ROLES = ['admin', 'manager', 'chef', 'kitchen_staff', 'waiter', 'staff'];

const emptyForm = () => ({
  username: '',
  email: '',
  password: '',
  password_confirm: '',
  first_name: '',
  last_name: '',
  role: 'staff',
  phone: '',
  department: '',
});

export default function Users() {
  const [users, setUsers] = useState([]);
  const [form, setForm] = useState(emptyForm());
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [loading, setLoading] = useState(false);

  const loadUsers = () => authAPI.listUsers().then(({ data }) => setUsers(data));

  useEffect(() => {
    loadUsers().catch(() => setError('Failed to load users.'));
  }, []);

  const handleChange = (e) => {
    setForm((prev) => ({ ...prev, [e.target.name]: e.target.value }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError('');
    setSuccess('');
    try {
      await authAPI.createUser(form);
      setSuccess('User created successfully.');
      setForm(emptyForm());
      await loadUsers();
    } catch (err) {
      const data = err.response?.data;
      setError(data?.password_confirm?.[0] || data?.username?.[0] || 'Failed to create user.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">User Management</h1>
        <p className="text-slate-500 mt-1">Create users and assign roles</p>
      </div>

      <form onSubmit={handleSubmit} className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm grid grid-cols-1 md:grid-cols-2 gap-4">
        {error && <div className="md:col-span-2 text-red-600 text-sm bg-red-50 p-3 rounded-lg">{error}</div>}
        {success && <div className="md:col-span-2 text-green-700 text-sm bg-green-50 p-3 rounded-lg">{success}</div>}

        {['username', 'email', 'first_name', 'last_name', 'password', 'password_confirm', 'phone', 'department'].map((field) => (
          <div key={field}>
            <label className="block text-sm font-medium text-slate-700 mb-1 capitalize">{field.replace('_', ' ')}</label>
            <input
              name={field}
              type={field.includes('password') ? 'password' : 'text'}
              required={['username', 'email', 'password', 'password_confirm'].includes(field)}
              value={form[field]}
              onChange={handleChange}
              className="w-full border border-slate-300 rounded-lg px-3 py-2"
            />
          </div>
        ))}

        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1">Role</label>
          <select name="role" value={form.role} onChange={handleChange} className="w-full border border-slate-300 rounded-lg px-3 py-2">
            {ROLES.map((r) => (
              <option key={r} value={r}>{roleLabels[r]}</option>
            ))}
          </select>
        </div>

        <div className="md:col-span-2">
          <button type="submit" disabled={loading} className="bg-blue-600 hover:bg-blue-700 text-white font-semibold px-6 py-2.5 rounded-lg">
            {loading ? 'Creating...' : 'Create User'}
          </button>
        </div>
      </form>

      <div>
        <h2 className="text-xl font-bold text-slate-900 mb-4">All Users</h2>
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
          <table className="w-full text-sm">
            <thead className="bg-slate-50 text-slate-500 uppercase text-xs">
              <tr>
                <th className="px-6 py-3 text-left">Username</th>
                <th className="px-6 py-3 text-left">Name</th>
                <th className="px-6 py-3 text-left">Email</th>
                <th className="px-6 py-3 text-left">Role</th>
                <th className="px-6 py-3 text-left">Phone</th>
                <th className="px-6 py-3 text-left">Department</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {users.map((u) => (
                <tr key={u.id} className="hover:bg-slate-50">
                  <td className="px-6 py-3 font-medium">{u.username}</td>
                  <td className="px-6 py-3">{`${u.first_name || ''} ${u.last_name || ''}`.trim() || '—'}</td>
                  <td className="px-6 py-3">{u.email}</td>
                  <td className="px-6 py-3">
                    <span className="bg-blue-100 text-blue-800 px-3 py-1 rounded-full text-xs font-medium">
                      {roleLabels[u.role] || u.role}
                    </span>
                  </td>
                  <td className="px-6 py-3">{u.profile?.phone || '—'}</td>
                  <td className="px-6 py-3">{u.profile?.department || '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div>
        <h2 className="text-xl font-bold text-slate-900 mb-4">📋 Default Test Accounts</h2>
        <p className="text-slate-600 text-sm mb-4">These accounts are available for testing and development:</p>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {[
            { user: 'admin', pass: 'admin123', role: 'Administrator', color: 'red' },
            { user: 'manager', pass: 'manager123', role: 'Manager', color: 'blue' },
            { user: 'chef', pass: 'chef123', role: 'Chef', color: 'orange' },
            { user: 'waiter', pass: 'waiter123', role: 'Waiter', color: 'green' },
            { user: 'kitchen_staff', pass: 'kitchen123', role: 'Kitchen Staff', color: 'purple' },
            { user: 'staff', pass: 'staff123', role: 'Staff', color: 'gray' },
          ].map((acc) => (
            <div key={acc.user} className={`bg-${acc.color}-50 border border-${acc.color}-200 rounded-lg p-4`}>
              <div className={`text-${acc.color}-900 font-bold mb-2`}>{acc.role}</div>
              <div className="text-sm space-y-1">
                <div><span className="text-gray-600">Username:</span> <code className="bg-white px-2 py-1 rounded text-xs font-mono">{acc.user}</code></div>
                <div><span className="text-gray-600">Password:</span> <code className="bg-white px-2 py-1 rounded text-xs font-mono">{acc.pass}</code></div>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
