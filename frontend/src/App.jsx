import { Routes, Route, Navigate } from 'react-router-dom';
import Layout from './components/Layout';
import GuestRoute from './components/GuestRoute';
import ProtectedRoute from './components/ProtectedRoute';
import Dashboard from './pages/Dashboard';
import Login from './pages/Login';
import Products from './pages/Products';
import StockMovements from './pages/StockMovements';
import Suppliers from './pages/Suppliers';
import Reports from './pages/Reports';
import FinancialDashboard from './pages/FinancialDashboard';
import PlaceKitchenOrder from './pages/PlaceKitchenOrder';
import PendingKitchenOrders from './pages/PendingKitchenOrders';
import ChefStockView from './pages/ChefStockView';
import ChefFlag from './pages/ChefFlag';
import Users from './pages/Users';
import WaiterTables from './pages/WaiterTables';
import WaiterOrder from './pages/WaiterOrder';
import WaiterOrders from './pages/WaiterOrders';
import WaiterBill from './pages/WaiterBill';
import ChefKitchen from './pages/ChefKitchen';
import ChefRecipes from './pages/ChefRecipes';
import RecipeManagement from './pages/RecipeManagement';
import StoreReceive from './pages/StoreReceive';
import StoreIssue from './pages/StoreIssue';
import StoreAlerts from './pages/StoreAlerts';
import PurchaseRequests from './pages/PurchaseRequests';
import Reconciliation from './pages/Reconciliation';
import StoreWastage from './pages/StoreWastage';
import StoreStock from './pages/StoreStock';
import ManagerTables from './pages/ManagerTables';
import ManagerCosts from './pages/ManagerCosts';
import PurchaseChainView from './pages/PurchaseChainView';
import PurchaseApprovedRequests from './pages/PurchaseApprovedRequests';
import PurchaseOrders from './pages/PurchaseOrders';
import { getDefaultRoute } from './utils/routes';
import { useAuth } from './context/AuthContext';

function HomeRedirect() {
  const { role, authenticated } = useAuth();
  if (!authenticated) return <Navigate to="/login" replace />;
  return <Navigate to={getDefaultRoute(role)} replace />;
}

export default function App() {
  return (
    <Routes>
      <Route
        path="/login"
        element={
          <GuestRoute>
            <Login />
          </GuestRoute>
        }
      />
      <Route
        path="/"
        element={
          <ProtectedRoute>
            <Layout />
          </ProtectedRoute>
        }
      >
        <Route index element={<HomeRedirect />} />
        <Route path="dashboard" element={<ProtectedRoute roles={['admin', 'manager', 'staff']}><Dashboard /></ProtectedRoute>} />
        <Route path="products" element={<ProtectedRoute roles={['admin', 'staff']}><Products /></ProtectedRoute>} />
        <Route path="stock" element={<ProtectedRoute roles={['admin', 'manager', 'staff']}><StockMovements /></ProtectedRoute>} />
        <Route path="suppliers" element={<ProtectedRoute roles={['admin', 'manager', 'staff']}><Suppliers /></ProtectedRoute>} />
        <Route path="reports" element={<ProtectedRoute roles={['admin', 'manager']}><Reports /></ProtectedRoute>} />
        <Route path="financials" element={<ProtectedRoute roles={['admin', 'manager']}><FinancialDashboard /></ProtectedRoute>} />
        <Route path="users" element={<ProtectedRoute roles={['admin']}><Users /></ProtectedRoute>} />
        <Route path="store/receive" element={<ProtectedRoute roles={['admin', 'manager', 'staff']}><StoreReceive /></ProtectedRoute>} />
        <Route path="store/issue" element={<ProtectedRoute roles={['admin', 'manager', 'staff']}><StoreIssue /></ProtectedRoute>} />
        <Route path="store/alerts" element={<ProtectedRoute roles={['admin', 'manager', 'staff', 'chef']}><StoreAlerts /></ProtectedRoute>} />
        <Route path="store/requests" element={<ProtectedRoute roles={['admin', 'manager', 'staff', 'chef', 'kitchen_staff']}><PurchaseRequests /></ProtectedRoute>} />
        <Route path="store/wastage" element={<ProtectedRoute roles={['admin', 'manager', 'staff']}><StoreWastage /></ProtectedRoute>} />
        <Route path="store/stock" element={<ProtectedRoute roles={['admin', 'manager', 'staff']}><StoreStock /></ProtectedRoute>} />
        <Route path="manager/reconciliation" element={<ProtectedRoute roles={['admin', 'manager']}><Reconciliation /></ProtectedRoute>} />
        <Route path="purchase/chain-view" element={<ProtectedRoute roles={['admin']}><PurchaseChainView /></ProtectedRoute>} />
        <Route path="purchase/requests" element={<ProtectedRoute roles={['admin']}><PurchaseApprovedRequests /></ProtectedRoute>} />
        <Route path="purchase/orders" element={<ProtectedRoute roles={['admin']}><PurchaseOrders /></ProtectedRoute>} />
        <Route path="manager/costs" element={<ProtectedRoute roles={['admin', 'manager']}><ManagerCosts /></ProtectedRoute>} />
        <Route path="chef/recipes" element={<ProtectedRoute roles={['chef', 'admin', 'manager']}><ChefRecipes /></ProtectedRoute>} />
        <Route path="chef/stock" element={<ProtectedRoute roles={['chef']}><ChefStockView /></ProtectedRoute>} />
        <Route path="chef/flag" element={<ProtectedRoute roles={['chef']}><ChefFlag /></ProtectedRoute>} />
        <Route path="recipes" element={<ProtectedRoute roles={['admin', 'manager', 'chef']}><RecipeManagement /></ProtectedRoute>} />
        <Route path="manager/tables" element={<ProtectedRoute roles={['admin', 'manager']}><ManagerTables /></ProtectedRoute>} />
        <Route path="tables" element={<Navigate to="/waiter/tables" replace />} />
        <Route path="waiter/tables" element={<ProtectedRoute roles={['waiter']}><WaiterTables /></ProtectedRoute>} />
        <Route path="waiter/order/:tableId" element={<ProtectedRoute roles={['waiter']}><WaiterOrder /></ProtectedRoute>} />
        <Route path="waiter/orders" element={<ProtectedRoute roles={['waiter']}><WaiterOrders /></ProtectedRoute>} />
        <Route path="waiter/bill/:orderId" element={<ProtectedRoute roles={['waiter']}><WaiterBill /></ProtectedRoute>} />
        <Route path="chef/kitchen" element={<ProtectedRoute roles={['chef']}><ChefKitchen /></ProtectedRoute>} />
        <Route path="kitchen" element={<Navigate to="/chef/kitchen" replace />} />
        <Route path="kitchen-orders" element={<Navigate to="/kitchen/place-order" replace />} />
        <Route path="kitchen/place-order" element={<ProtectedRoute roles={['kitchen_staff']}><PlaceKitchenOrder /></ProtectedRoute>} />
        <Route path="kitchen/pending-orders" element={<ProtectedRoute roles={['chef']}><PendingKitchenOrders /></ProtectedRoute>} />
        <Route path="kitchen/stock" element={<ProtectedRoute roles={['chef']}><ChefStockView /></ProtectedRoute>} />
      </Route>
      <Route path="*" element={<HomeRedirect />} />
    </Routes>
  );
}
