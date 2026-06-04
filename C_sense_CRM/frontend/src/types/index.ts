// API Response Types
export interface ApiResponse<T> {
  data: T;
  message?: string;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  size: number;
  pages: number;
}

// User Types
export enum UserRole {
  ADMIN = 'admin',
  CUSTOMER = 'customer',
  FIELD_AGENT = 'field_agent',
  TECHNICIAN = 'technician',
}

export interface User {
  id: string;
  email: string;
  full_name: string;
  role: UserRole;
  is_active: boolean;
  created_at: string;
  updated_at: string;
  last_login?: string;
}

export interface UserCreate {
  email: string;
  full_name: string;
  password: string;
  role?: UserRole;
}

export interface LoginRequest {
  email: string;
  password: string;
}

export interface AuthToken {
  access_token: string;
  token_type: string;
}

// Customer Types
export enum SubscriptionStatus {
  ACTIVE = 'active',
  INACTIVE = 'inactive',
  SUSPENDED = 'suspended',
  TRIAL = 'trial',
}

export enum SubscriptionPlanType {
  SMALL = 'small',
  MEDIUM = 'medium',
  ENTERPRISE = 'enterprise',
}

export interface Customer {
  id: string;
  name: string;
  email: string;
  phone?: string;
  organization: string;
  address?: string;
  city?: string;
  state?: string;
  country?: string;
  postal_code?: string;
  industry?: string;
  region?: string;
  subscription_status: SubscriptionStatus;
  subscription_plan?: SubscriptionPlanType;
  user_id?: string;
  device_count: number;
  total_alerts: number;
  created_at: string;
  updated_at: string;
}

export interface CustomerCreate {
  name: string;
  email: string;
  phone?: string;
  organization: string;
  address?: string;
  city?: string;
  state?: string;
  country?: string;
  postal_code?: string;
  industry?: string;
  region?: string;
  subscription_status?: SubscriptionStatus;
  subscription_plan?: SubscriptionPlanType;
}

// Device Types
export enum DeviceStatus {
  ACTIVE = 'active',
  OFFLINE = 'offline',
  ERROR = 'error',
  MAINTENANCE = 'maintenance',
}

export enum AlertType {
  FIRE_DETECTION = 'fire_detection',
  FALL_DETECTION = 'fall_detection',
  SMOKE_DETECTION = 'smoke_detection',
  ALPR = 'alpr',
  INTRUSION = 'intrusion',
  CROWD_DETECTION = 'crowd_detection',
  WEAPON_DETECTION = 'weapon_detection',
  CUSTOM = 'custom',
}

export interface DeviceLocation {
  latitude?: number;
  longitude?: number;
  address?: string;
}

export interface UseCase {
  type: AlertType;
  enabled: boolean;
  config?: Record<string, any>;
}

export interface Device {
  id: string;
  device_id: string;
  name: string;
  ip_address: string;
  location?: DeviceLocation;
  status: DeviceStatus;
  use_cases: UseCase[];
  customer_id: string;
  last_heartbeat?: string;
  firmware_version?: string;
  alert_count: number;
  created_at: string;
  updated_at: string;
}

export interface DeviceCreate {
  device_id: string;
  name: string;
  ip_address: string;
  location?: DeviceLocation;
  status?: DeviceStatus;
  use_cases?: UseCase[];
  customer_id: string;
}

// Alert Types
export enum AlertSeverity {
  LOW = 'low',
  MEDIUM = 'medium',
  HIGH = 'high',
  CRITICAL = 'critical',
}

export interface Alert {
  id: string;
  type: AlertType;
  severity: AlertSeverity;
  message: string;
  metadata?: Record<string, any>;
  snapshot_url?: string;
  video_url?: string;
  device_id: string;
  customer_id: string;
  timestamp: string;
  acknowledged: boolean;
  acknowledged_by?: string;
  acknowledged_at?: string;
  resolved: boolean;
  resolved_by?: string;
  resolved_at?: string;
  created_at: string;
  updated_at: string;
}

export interface AlertCreate {
  type: AlertType;
  severity?: AlertSeverity;
  message: string;
  metadata?: Record<string, any>;
  snapshot_url?: string;
  video_url?: string;
  device_id: string;
  timestamp?: string;
}

// Subscription Types
export enum SubscriptionPlan {
  BASIC = 'basic',
  PRO = 'pro',
  ENTERPRISE = 'enterprise',
}

export interface Subscription {
  id: string;
  customer_id: string;
  plan: SubscriptionPlan;
  status: SubscriptionStatus;
  start_date: string;
  end_date?: string;
  device_limit: number;
  alert_limit: number;
  features: string[];
  current_device_count: number;
  current_alert_count: number;
  last_billing_date?: string;
  next_billing_date?: string;
  created_at: string;
  updated_at: string;
}

// Dashboard Types
export interface DashboardStats {
  total_footfalls: number;         // Total website visitors/footfalls
  free_trial_users: number;        // Users on free trial  
  total_signups: number;           // Total user signups
  active_users: number;            // Currently active users
  subscriptions_expiring_soon: number; // Subscriptions ending within 30 days
  churned_users: number;           // Users who have cancelled/churned
  revenue_today: number;           // Today's revenue
  conversion_rate: number;         // Trial to paid conversion rate
  alerts_by_type: Record<string, number>;
  alerts_by_severity: Record<string, number>;
  top_customers: Array<{
    id: string;
    name: string;
    revenue: number;
    usage: number;
  }>;
}

// Filter Types
export interface AlertFilters {
  device_id?: string;
  customer_id?: string;
  alert_type?: AlertType;
  severity?: AlertSeverity;
  start_date?: string;
  end_date?: string;
  acknowledged?: boolean;
  resolved?: boolean;
  search?: string;
}

export interface DeviceFilters {
  customer_id?: string;
  status?: DeviceStatus;
  location?: string;
  search?: string;
}

export interface CustomerFilters {
  region?: string;
  industry?: string;
  subscription_status?: SubscriptionStatus;
  reseller_id?: string;
  search?: string;
}

// Reseller Types
export interface Reseller {
  id: string;
  name: string;
  email: string;
  phone?: string;
  organization: string;
  address?: string;
  city?: string;
  state?: string;
  country?: string;
  postal_code?: string;
  commission_rate: number;
  is_active: boolean;
  customer_count: number;
  total_revenue: number;
  created_at: string;
  updated_at: string;
}

export interface ResellerCreate {
  name: string;
  email: string;
  phone?: string;
  organization: string;
  address?: string;
  city?: string;
  state?: string;
  country?: string;
  postal_code?: string;
  commission_rate?: number;
  is_active?: boolean;
}

export interface ResellerFilters {
  is_active?: boolean;
  search?: string;
}
