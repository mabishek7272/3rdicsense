import axios, { AxiosResponse } from 'axios';
import { 
  User, 
  Customer, 
  Device, 
  Alert, 
  Subscription, 
  DashboardStats,
  LoginRequest,
  AuthToken,
  CustomerCreate,
  DeviceCreate,
  AlertCreate,
  PaginatedResponse,
  AlertFilters,
  DeviceFilters,
  CustomerFilters,
  Reseller,
  ResellerCreate,
  ResellerFilters
} from '@/types';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8002';

// Create axios instance
const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Token management
let authToken: string | null = localStorage.getItem('authToken');

export const setAuthToken = (token: string) => {
  authToken = token;
  localStorage.setItem('authToken', token);
  api.defaults.headers.common['Authorization'] = `Bearer ${token}`;
};

export const removeAuthToken = () => {
  authToken = null;
  localStorage.removeItem('authToken');
  delete api.defaults.headers.common['Authorization'];
};

// Set token if exists
if (authToken) {
  api.defaults.headers.common['Authorization'] = `Bearer ${authToken}`;
}

// Response interceptor for handling auth errors
api.interceptors.response.use(
  (response: any) => response,
  (error: any) => {
    if (error.response?.status === 401) {
      removeAuthToken();
      window.location.href = '/login';
    }
    return Promise.reject(error);
  }
);

// Auth API
export const authAPI = {
  login: async (credentials: LoginRequest): Promise<AuthToken> => {
    const response: AxiosResponse<AuthToken> = await api.post('/api/auth/login', credentials);
    return response.data;
  },

  register: async (userData: any): Promise<User> => {
    const response: AxiosResponse<User> = await api.post('/api/auth/register', userData);
    return response.data;
  },

  getCurrentUser: async (): Promise<User> => {
    const response: AxiosResponse<User> = await api.get('/api/auth/me');
    return response.data;
  },

  getUsers: async (skip: number = 0, limit: number = 20): Promise<User[]> => {
    const response: AxiosResponse<User[]> = await api.get('/api/auth/users', {
      params: { skip, limit }
    });
    return response.data;
  },
};

// Customer API
export const customerAPI = {
  getCustomers: async (
    skip: number = 0, 
    limit: number = 20, 
    filters: CustomerFilters = {}
  ): Promise<PaginatedResponse<Customer>> => {
    const response: AxiosResponse<PaginatedResponse<Customer>> = await api.get('/api/customers', {
      params: { skip, limit, ...filters }
    });
    return response.data;
  },

  getCustomer: async (id: string): Promise<Customer> => {
    const response: AxiosResponse<Customer> = await api.get(`/api/customers/${id}`);
    return response.data;
  },

  createCustomer: async (customerData: CustomerCreate): Promise<Customer> => {
    const response: AxiosResponse<Customer> = await api.post('/api/customers', customerData);
    return response.data;
  },

  updateCustomer: async (id: string, customerData: Partial<CustomerCreate>): Promise<Customer> => {
    const response: AxiosResponse<Customer> = await api.put(`/api/customers/${id}`, customerData);
    return response.data;
  },

  deleteCustomer: async (id: string): Promise<void> => {
    await api.delete(`/api/customers/${id}`);
  },
};

// Device API
export const deviceAPI = {
  getDevices: async (
    skip: number = 0, 
    limit: number = 20, 
    filters: DeviceFilters = {}
  ): Promise<PaginatedResponse<Device>> => {
    const response: AxiosResponse<PaginatedResponse<Device>> = await api.get('/api/devices', {
      params: { skip, limit, ...filters }
    });
    return response.data;
  },

  getDevice: async (id: string): Promise<Device> => {
    const response: AxiosResponse<Device> = await api.get(`/api/devices/${id}`);
    return response.data;
  },

  createDevice: async (deviceData: DeviceCreate): Promise<Device> => {
    const response: AxiosResponse<Device> = await api.post('/api/devices', deviceData);
    return response.data;
  },

  updateDevice: async (id: string, deviceData: Partial<DeviceCreate>): Promise<Device> => {
    const response: AxiosResponse<Device> = await api.put(`/api/devices/${id}`, deviceData);
    return response.data;
  },

  deleteDevice: async (id: string): Promise<void> => {
    await api.delete(`/api/devices/${id}`);
  },

  sendHeartbeat: async (deviceId: string): Promise<void> => {
    await api.post(`/api/devices/${deviceId}/heartbeat`);
  },
};

// Alert API
export const alertAPI = {
  getAlerts: async (
    skip: number = 0, 
    limit: number = 20, 
    filters: AlertFilters = {}
  ): Promise<PaginatedResponse<Alert>> => {
    const response: AxiosResponse<PaginatedResponse<Alert>> = await api.get('/api/alerts', {
      params: { skip, limit, ...filters }
    });
    return response.data;
  },

  getAlert: async (id: string): Promise<Alert> => {
    const response: AxiosResponse<Alert> = await api.get(`/api/alerts/${id}`);
    return response.data;
  },

  createAlert: async (alertData: AlertCreate): Promise<Alert> => {
    const response: AxiosResponse<Alert> = await api.post('/api/alerts', alertData);
    return response.data;
  },

  acknowledgeAlert: async (id: string): Promise<Alert> => {
    const response: AxiosResponse<Alert> = await api.put(`/api/alerts/${id}/acknowledge`);
    return response.data;
  },

  resolveAlert: async (id: string): Promise<Alert> => {
    const response: AxiosResponse<Alert> = await api.put(`/api/alerts/${id}/resolve`);
    return response.data;
  },
};

// Subscription API
export const subscriptionAPI = {
  getSubscriptionByCustomer: async (customerId: string): Promise<Subscription> => {
    const response: AxiosResponse<Subscription> = await api.get(`/api/subscriptions/customer/${customerId}`);
    return response.data;
  },

  createSubscription: async (subscriptionData: any): Promise<Subscription> => {
    const response: AxiosResponse<Subscription> = await api.post('/api/subscriptions', subscriptionData);
    return response.data;
  },

  updateSubscription: async (id: string, subscriptionData: any): Promise<Subscription> => {
    const response: AxiosResponse<Subscription> = await api.put(`/api/subscriptions/${id}`, subscriptionData);
    return response.data;
  },
};

// Reseller API
export const resellerAPI = {
  getResellers: async (
    skip: number = 0, 
    limit: number = 20, 
    filters: ResellerFilters = {}
  ): Promise<PaginatedResponse<Reseller>> => {
    const response: AxiosResponse<PaginatedResponse<Reseller>> = await api.get('/api/resellers', {
      params: { skip, limit, ...filters }
    });
    return response.data;
  },

  getReseller: async (id: string): Promise<Reseller> => {
    const response: AxiosResponse<Reseller> = await api.get(`/api/resellers/${id}`);
    return response.data;
  },

  createReseller: async (resellerData: ResellerCreate): Promise<Reseller> => {
    const response: AxiosResponse<Reseller> = await api.post('/api/resellers', resellerData);
    return response.data;
  },

  updateReseller: async (id: string, resellerData: Partial<ResellerCreate>): Promise<Reseller> => {
    const response: AxiosResponse<Reseller> = await api.put(`/api/resellers/${id}`, resellerData);
    return response.data;
  },

  deleteReseller: async (id: string): Promise<void> => {
    await api.delete(`/api/resellers/${id}`);
  },

  assignCustomer: async (resellerId: string, customerId: string): Promise<void> => {
    await api.post(`/api/resellers/${resellerId}/assign-customer`, { customer_id: customerId });
  },

  unassignCustomer: async (resellerId: string, customerId: string): Promise<void> => {
    await api.post(`/api/resellers/${resellerId}/unassign-customer`, { customer_id: customerId });
  },
};

// Dashboard API
export const dashboardAPI = {
  getStats: async (): Promise<DashboardStats> => {
    const response: AxiosResponse<DashboardStats> = await api.get('/api/dashboard/stats');
    return response.data;
  },
};

export default api;
