import api from './axios';

export const storeAPI = {
  receiveDelivery: (data) => api.post('/store/deliveries/', data),
  listDeliveries: () => api.get('/store/deliveries/'),
  createKitchenIssue: (data) => api.post('/store/kitchen-issues/', data),
  listKitchenIssues: () => api.get('/store/kitchen-issues/'),
  recipeConsume: (data) => api.post('/store/recipe-consumption/consume/', data),
  posDishPrepared: (data) => api.post('/store/recipe-consumption/pos-dish-prepared/', data),
  listRecipeLogs: () => api.get('/store/recipe-consumption/'),
  batchRecipeConsume: (items) => api.post('/store/recipe-consumption/batch-consume/', { items }),
  recordWastage: (data) => api.post('/store/wastage/', data),
  getAlerts: () => api.get('/store/alerts/'),
  acknowledgeAlert: (alertId) => api.patch('/store/alerts/acknowledge/', { alert_id: alertId }),
  listPurchaseRequests: (params) => api.get('/store/purchase-requests/', { params }),
  createPurchaseRequest: (data) => api.post('/store/purchase-requests/', data),
  submitPurchaseRequest: (id) => api.post(`/store/purchase-requests/${id}/submit/`),
  approvePurchaseRequest: (id, data) => api.post(`/store/purchase-requests/${id}/approve-fb/`, data),
  rejectPurchaseRequest: (id, notes) => api.post(`/store/purchase-requests/${id}/reject/`, { notes }),
  convertToPO: (id, supplierId) => api.post(`/store/purchase-requests/${id}/convert-to-po/`, { supplier_id: supplierId }),
  getReconciliation: (year, month) => api.get('/store/reconciliation/', { params: { year, month } }),
  generateReconciliation: (year, month) => api.post('/store/reconciliation/', { year, month }),
  explainVariance: (lineId, explanation) => api.patch('/store/reconciliation/', { line_id: lineId, explanation }),
};

export default storeAPI;
