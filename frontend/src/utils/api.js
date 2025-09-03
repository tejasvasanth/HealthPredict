import axios from 'axios';

// Create axios instance with base configuration
const api = axios.create({
  baseURL: process.env.NODE_ENV === 'production' ? '/api' : 'http://localhost:8000/api',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor to add auth token
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('token');
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Response interceptor to handle errors
api.interceptors.response.use(
  (response) => {
    return response;
  },
  (error) => {
    if (error.response?.status === 401) {
      // Token expired or invalid
      localStorage.removeItem('token');
      localStorage.removeItem('user');
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

// API endpoints
export const authAPI = {
  login: (credentials) => api.post('/login', credentials),
};

export const patientAPI = {
  getData: (patientId) => api.get(`/patient/${patientId}/data`),
  predictRisk: (patientId) => api.post(`/patient/${patientId}/predict`),
  explainRisk: (patientId) => api.post(`/patient/${patientId}/explain`),
  getRealtimeAssessment: (patientId) => api.post(`/patient/${patientId}/realtime-assessment`),
};

export const cohortAPI = {
  getAll: () => api.get('/cohort'),
};

export const healthAPI = {
  check: () => api.get('/health'),
};

export default api;