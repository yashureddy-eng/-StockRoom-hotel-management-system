import { Outlet, NavLink, useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { roleLabels } from '../utils/routes';

const navItems = [
  { to: '/dashboard', label: 'Dashboard', roles: ['admin', 'manager', 'staff'] },
  { to: '/products', label: 'Products', roles: ['admin', 'staff'] },
  { to: '/stock', label: 'Stock Movements', roles: ['admin', 'manager', 'staff'] },
  { to: '/suppliers', label: 'Suppliers', roles: ['admin', 'manager'] },
  { to: '/reports', label: 'Reports', roles: ['admin', 'manager'] },
  { to: '/financials', label: 'Financial Dashboard', roles: ['admin', 'manager'] },
  { to: '/store/receive', label: 'Receive Delivery', roles: ['admin', 'manager', 'staff'] },
  { to: '/store/issue', label: 'Issue to Kitchen', roles: ['admin', 'manager', 'staff'] },
  { to: '/store/alerts', label: 'Par Alerts', roles: ['admin', 'manager', 'staff', 'chef'] },
  { to: '/store/requests', label: 'Purchase Requests', roles: ['admin', 'manager', 'staff', 'chef', 'kitchen_staff'] },
  { to: '/store/wastage', label: 'Wastage & Spoilage', roles: ['admin', 'manager', 'staff'] },
  { to: '/manager/costs', label: 'Cost Breakdown', roles: ['admin', 'manager'] },
  { to: '/purchase/chain-view', label: 'Chain Stock View', roles: ['admin'] },
  { to: '/purchase/requests', label: 'Approved Requests', roles: ['admin'] },
  { to: '/purchase/orders', label: 'Vendor Orders', roles: ['admin'] },
  { to: '/manager/reconciliation', label: 'Reconciliation', roles: ['admin', 'manager'] },
  { to: '/manager/tables', label: 'Table Management', roles: ['admin', 'manager'] },
  { to: '/users', label: 'User Management', roles: ['admin'] },
  { to: '/kitchen/place-order', label: 'Place Kitchen Order', roles: ['kitchen_staff'] },
  { to: '/chef/kitchen', label: 'Kitchen Display', roles: ['chef'] },
  { to: '/recipes', label: 'Menu Recipes', roles: ['admin', 'manager', 'chef'] },
  { to: '/chef/recipes', label: 'End of Service Log', roles: ['chef', 'admin', 'manager'] },
  { to: '/kitchen/stock', label: 'Stock Levels', roles: ['chef'] },
  { to: '/waiter/tables', label: 'Tables', roles: ['waiter'] },
  { to: '/waiter/orders', label: 'My Orders', roles: ['waiter'] },
];

export default function Layout() {
  const { user, role, logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  const visibleNav = navItems.filter((item) => item.roles.includes(role));
  const chefBottomNav = [
    { to: '/chef/kitchen', label: 'Kitchen' },
    { to: '/chef/stock', label: 'Stock' },
    { to: '/chef/recipes', label: 'Recipes' },
    { to: '/chef/flag', label: 'Order' },
  ];

  const handleLogout = () => {
    logout();
    navigate('/login', { replace: true });
  };

  return (
    <div className="min-h-screen flex flex-col lg:flex-row">
      <aside className="hidden lg:flex w-64 bg-slate-900 text-white flex-col">
        <div className="p-6 border-b border-slate-700">
          <h1 className="text-xl font-bold">StockRoom</h1>
          <p className="text-slate-400 text-sm mt-1">Inventory System</p>
        </div>
        <nav className="flex-1 p-4 space-y-1">
          {visibleNav.map(({ to, label }) => (
            <NavLink
              key={to}
              to={to}
              className={({ isActive }) =>
                `block px-4 py-2.5 rounded-lg text-sm font-medium transition-colors ${
                  isActive
                    ? 'bg-blue-600 text-white'
                    : 'text-slate-300 hover:bg-slate-800 hover:text-white'
                }`
              }
            >
              {label}
            </NavLink>
          ))}
        </nav>
        <div className="p-4 border-t border-slate-700">
          <div className="px-4 py-2 mb-2">
            <p className="text-sm font-medium truncate">{user?.username}</p>
            <p className="text-xs text-slate-400">{roleLabels[role] || role}</p>
          </div>
          <button
            onClick={handleLogout}
            className="w-full px-4 py-2.5 rounded-lg text-sm font-medium text-slate-300 hover:bg-slate-800 hover:text-white transition-colors text-left"
          >
            Sign Out
          </button>
        </div>
      </aside>
      <main className="flex-1 p-8 overflow-auto pb-28 lg:pb-8">
        <Outlet />
      </main>
      {role === 'chef' && (
        <nav className="fixed inset-x-0 bottom-0 z-50 lg:hidden bg-white border-t border-slate-200 shadow-inner">
          <div className="flex justify-between px-2 py-3">
            {chefBottomNav.map((item) => {
              const isActive = location.pathname === item.to;
              return (
                <NavLink
                  key={item.to}
                  to={item.to}
                  className={`flex-1 text-center text-xs font-medium py-2 rounded-lg mx-1 ${
                    isActive ? 'bg-slate-900 text-white' : 'text-slate-600 bg-slate-100'
                  }`}
                >
                  {item.label}
                </NavLink>
              );
            })}
          </div>
        </nav>
      )}
    </div>
  );
}
