import api from './axios';

export const financialsAPI = {
  revenueDaily: () => api.get('/financials/revenue/daily/'),
  revenueWeekly: () => api.get('/financials/revenue/weekly/'),
  revenueMonthly: () => api.get('/financials/revenue/monthly/'),
  today: () => api.get('/financials/today/'),
  summary: (period = 'week') => api.get('/financials/summary/', { params: { period } }),
  paymentBreakdown: (period = 'month') => api.get('/financials/payment-breakdown/', { params: { period } }),
  topItems: (period = 'month') => api.get('/financials/top-items/', { params: { period } }),
  stockPaid: () => api.get('/financials/stock-paid/'),
  staffPerformance: (period = 'month') => api.get('/financials/staff-performance/', { params: { period } }),
  widget: () => api.get('/financials/widget/'),
  exportCSV: (type = 'today') => api.get('/financials/export/csv/', { params: { type }, responseType: 'blob' }),
  exportPDF: () => api.get('/financials/export/pdf/', { responseType: 'blob' }),
};
