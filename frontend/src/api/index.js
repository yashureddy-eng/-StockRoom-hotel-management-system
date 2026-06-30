import api from './axios';

export const authAPI = {
  login: (credentials) => api.post('/auth/login/', credentials),
  register: (data) => api.post('/auth/register/', data),
  listUsers: () => api.get('/auth/users/'),
  createUser: (data) => api.post('/auth/users/create/', data),
};

export const productsAPI = {
  list: (params) => api.get('/products/', { params }),
  get: (id) => api.get(`/products/${id}/`),
  create: (data) => api.post('/products/', data),
  update: (id, data) => api.put(`/products/${id}/`, data),
  delete: (id) => api.delete(`/products/${id}/`),
  getRecipe: (id) => api.get(`/products/${id}/recipe/`),
  updateRecipe: (id, data) => api.post(`/products/${id}/recipe/`, data),
};

export const categoriesAPI = {
  list: () => api.get('/categories/'),
  create: (data) => api.post('/categories/', data),
  update: (id, data) => api.put(`/categories/${id}/`, data),
  delete: (id) => api.delete(`/categories/${id}/`),
};

export const stockAPI = {
  movements: (params) => api.get('/stock/movements/', { params }),
  createMovement: (data) => api.post('/stock/movements/', data),
  lowAlert: () => api.get('/stock/low-alert/'),
  balances: () => api.get('/stock/balances/'),
  balancesLow: () => api.get('/stock/balances/low-stock/'),
  receive: (data) => api.post('/stock/receive/', data),
  issue: (data) => api.post('/stock/issue/', data),
  wastage: (data) => api.post('/stock/wastage/', data),
  ledger: (params) => api.get('/stock/ledger/', { params }),
  purchaseRequests: (params) => api.get('/stock/purchase-requests/', { params }),
  createPurchaseRequest: (data) => api.post('/stock/purchase-requests/', data),
  approvePurchaseRequest: (id) => api.patch(`/stock/purchase-requests/${id}/approve/`),
};

import { storeAPI } from './store';

export { storeAPI };

export const suppliersAPI = {
  list: (params) => api.get('/suppliers/', { params }),
  create: (data) => api.post('/suppliers/', data),
  update: (id, data) => api.put(`/suppliers/${id}/`, data),
  delete: (id) => api.delete(`/suppliers/${id}/`),
  purchaseOrders: (params) => api.get('/purchase-orders/', { params }),
  createPO: (data) => api.post('/purchase-orders/', data),
  receivePO: (id, quantity) => api.patch(`/purchase-orders/${id}/receive/`, { quantity }),
};

export const reportsAPI = {
  summary: () => api.get('/reports/summary/'),
  defects: () => api.get('/reports/defects/'),
  waste: () => api.get('/reports/waste/'),
  lowStock: () => api.get('/reports/low-stock/'),
  reorderSuggestions: () => api.get('/reports/reorder-suggestions/'),
  exportCSV: (type) => api.get('/reports/export/csv/', { params: { type }, responseType: 'blob' }),
};

export const kitchenAPI = {
  createOrder: (data) => api.post('/kitchen-orders/', data),
  listOrders: (params) => api.get('/kitchen-orders/', { params }),
  myOrders: () => api.get('/kitchen-orders/my-orders/'),
  approve: (id, data) => api.patch(`/kitchen-orders/${id}/approve/`, data),
  reject: (id) => api.patch(`/kitchen-orders/${id}/reject/`),
};
