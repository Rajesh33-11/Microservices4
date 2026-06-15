import axios from 'axios';
import toast from 'react-hot-toast';

const api = axios.create({ baseURL: '' });

// Request interceptor — every request కి token add చేయడం
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('token');
    if (token) config.headers.Authorization = `Bearer ${token}`;
    return config;
  },
  (error) => Promise.reject(error)
);

// Response interceptor — errors handle చేయడం
api.interceptors.response.use(
  (response) => response,
  (error) => {
    const msg = error.response?.data?.detail || 'Something went wrong';
    if (error.response?.status === 401) {
      localStorage.clear();
      window.location.href = '/login';
    } else if (error.response?.status !== 404) {
      toast.error(msg);
    }
    return Promise.reject(error);
  }
);

// ── Inventory Service API ──────────────────────────────────
export const inventoryAPI = {
  getProducts:    (params) => api.get('/api/inventory/products', { params }),
  getProduct:     (id)     => api.get(`/api/inventory/products/${id}`),
  createProduct:  (data)   => api.post('/api/inventory/products', data),
  updateProduct:  (id, d)  => api.patch(`/api/inventory/products/${id}`, d),
  adjustStock:    (data)   => api.post('/api/inventory/stock/adjust', data),
  getMovements:   (id)     => api.get(`/api/inventory/stock/movements/${id}`),
};

// ── Order Service API ──────────────────────────────────────
export const orderAPI = {
  createOrder:    (data)   => api.post('/api/orders/orders', data),
  getOrder:       (id)     => api.get(`/api/orders/orders/${id}`),
  getUserOrders:  (userId) => api.get(`/api/orders/orders/user/${userId}`),
  getAllOrders:   (params) => api.get('/api/orders/orders', { params }),
  updateStatus:   (id, s)  => api.patch(`/api/orders/orders/${id}/status`, null, { params: { new_status: s } }),
};

// ── User Service API ───────────────────────────────────────
export const userAPI = {
  login:        (data)  => api.post('/api/users/auth/login', data),
  getMe:        ()      => api.get('/api/users/auth/me'),
  getUsers:     ()      => api.get('/api/users/users'),
  createUser:   (data)  => api.post('/api/users/users', data),
  deleteUser:   (id)    => api.delete(`/api/users/users/${id}`),
};

export default api;
