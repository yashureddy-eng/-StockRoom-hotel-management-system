import api from './axios';

export const ordersAPI = {
  getMenu: () => api.get('/orders/menu/'),
  checkStock: (menuItemId, quantity = 1) =>
    api.get(`/orders/check-stock/${menuItemId}/`, { params: { quantity } }),
  getTables: () => api.get('/orders/tables/'),
  createTable: (data) => api.post('/orders/tables/', data),
  updateTable: (id, data) => api.patch(`/orders/tables/${id}/`, data),
  deleteTable: (id) => api.delete(`/orders/tables/${id}/`),
  listOrders: (params) => api.get('/orders/', { params }),
  getOrder: (id) => api.get(`/orders/${id}/`),
  createOrder: (data) => api.post('/orders/', data),
  updateDetails: (id, data) => api.patch(`/orders/${id}/update-details/`, data),
  cancelOrder: (id) => api.post(`/orders/${id}/cancel/`),
  sendToKitchen: (id, data = {}) => api.post(`/orders/${id}/send-to-kitchen/`, data),
  addItem: (id, menuItemId, quantity) =>
    api.post(`/orders/${id}/add-item/`, { menu_item_id: menuItemId, quantity }),
  updateItem: (id, itemId, quantity) =>
    api.post(`/orders/${id}/update-item/`, { item_id: itemId, quantity }),
  removeItem: (id, itemId) => api.post(`/orders/${id}/remove-item/`, { item_id: itemId }),
  clearItems: (id) => api.post(`/orders/${id}/clear-items/`),
  markServed: (id) => api.post(`/orders/${id}/mark-served/`),
  generateBill: (id) => api.post(`/orders/${id}/generate-bill/`),
  repeatLast: (tableId) => api.get('/orders/repeat-last/', { params: { table_id: tableId } }),
  getKitchen: () => api.get('/orders/kitchen/'),
  kitchenAction: (orderId, action, data = {}) =>
    api.post(`/orders/kitchen/${orderId}/${action}/`, data),
  getBill: (id) => api.get(`/bills/${id}/`),
  payBill: (id, data) => api.patch(`/bills/${id}/pay/`, data),
  splitBill: (id, splits, save = true) =>
    api.post(`/bills/${id}/split/`, { splits, save }),
  getBillSplits: (id) => api.get(`/bills/${id}/splits/`),
  markComplimentary: (billId, itemId, complimentary = true) =>
    api.post(`/bills/${billId}/complimentary/`, { item_id: itemId, complimentary }),
  submitReview: (data) => api.post('/reviews/', data),
  reviewSummary: () => api.get('/reviews/summary/'),
  managerExtras: () => api.get('/orders/manager-extras/'),
  markUnavailable: (menuItemId, unavailable = true) =>
    api.post(`/orders/menu/${menuItemId}/unavailable/`, { unavailable }),
  mergeTables: (tableIds) => api.post('/orders/tables/merge/', { table_ids: tableIds }),
};

export default ordersAPI;
