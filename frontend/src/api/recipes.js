import api from './axios';

export const recipesAPI = {
  list: () => api.get('/recipes/'),
  get: (id) => api.get(`/recipes/${id}/`),
  create: (data) => api.post('/recipes/', data),
  update: (id, data) => api.put(`/recipes/${id}/`, data),
  delete: (id) => api.delete(`/recipes/${id}/`),
};

export default recipesAPI;
