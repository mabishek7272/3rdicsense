import React, { useState, useEffect } from 'react';
import { Bell, Camera, User, AlertTriangle, CheckCircle, Info, Filter, Search, Clock } from 'lucide-react';

interface Notification {
  _id: string;
  type: string;
  title: string;
  message: string;
  priority: 'info' | 'high' | 'critical';
  category: string;
  read: boolean;
  timestamp: string;
  metadata?: any;
}

interface LoginLog {
  _id: string;
  user_email: string;
  action: 'login' | 'logout';
  timestamp: string;
  ip_address?: string;
  user_agent?: string;
  success: boolean;
}

const NotificationsPage: React.FC = () => {
  const [notifications, setNotifications] = useState<Notification[]>([]);
  const [loginLogs, setLoginLogs] = useState<LoginLog[]>([]);
  const [activeTab, setActiveTab] = useState<'notifications' | 'login_logs'>('notifications');
  const [loading, setLoading] = useState(false);
  const [filter, setFilter] = useState<'all' | 'unread' | 'camera_health' | 'user_activity'>('all');
  const [searchTerm, setSearchTerm] = useState('');

  const fetchNotifications = async () => {
    try {
      setLoading(true);
      const token = localStorage.getItem('csense_auth_token');
      
      const params = new URLSearchParams({
        limit: '100',
        ...(filter !== 'all' && filter !== 'unread' && { category: filter }),
        ...(filter === 'unread' && { unread_only: 'true' })
      });

      const response = await fetch(`/api/notifications?${params}`, {
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        }
      });

      if (response.ok) {
        const data = await response.json();
        setNotifications(data.notifications || []);
      }
    } catch (error) {
      console.error('Error fetching notifications:', error);
    } finally {
      setLoading(false);
    }
  };

  const fetchLoginLogs = async () => {
    try {
      setLoading(true);
      const token = localStorage.getItem('csense_auth_token');
      const response = await fetch('/api/admin/login-logs?limit=100', {
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        }
      });

      if (response.ok) {
        const data = await response.json();
        setLoginLogs(data.logs || []);
      }
    } catch (error) {
      console.error('Error fetching login logs:', error);
    } finally {
      setLoading(false);
    }
  };

  const markAsRead = async (notificationId: string) => {
    try {
      const token = localStorage.getItem('csense_auth_token');
      const response = await fetch(`/api/notifications/${notificationId}/read`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        }
      });

      if (response.ok) {
        setNotifications(prev => 
          prev.map(n => n._id === notificationId ? { ...n, read: true } : n)
        );
      }
    } catch (error) {
      console.error('Error marking notification as read:', error);
    }
  };

  useEffect(() => {
    if (activeTab === 'notifications') {
      fetchNotifications();
    } else {
      fetchLoginLogs();
    }

    // Add FCM notification listener for alerts page refresh
    const handleFCMNotification = () => {
      if (activeTab === 'notifications') {
        console.log('FCM notification received, refreshing alerts page');
        fetchNotifications();
      }
    };

    // Listen for FCM notifications
    document.addEventListener('fcmNotificationReceived', handleFCMNotification);

    return () => {
      document.removeEventListener('fcmNotificationReceived', handleFCMNotification);
    };
  }, [activeTab, filter]);

  const getNotificationIcon = (type: string, category: string) => {
    switch (category) {
      case 'camera_health':
        return <Camera className="w-5 h-5" />;
      case 'user_activity':
        return <User className="w-5 h-5" />;
      default:
        return <Info className="w-5 h-5" />;
    }
  };

  const getPriorityColor = (priority: string) => {
    switch (priority) {
      case 'critical':
        return 'text-red-600 bg-red-100 border-red-300';
      case 'high':
        return 'text-orange-600 bg-orange-100 border-orange-300';
      default:
        return 'text-blue-600 bg-blue-100 border-blue-300';
    }
  };

  const formatTimestamp = (timestamp: string) => {
    try {
      return new Date(timestamp).toLocaleString();
    } catch {
      return 'Unknown';
    }
  };

  const filteredNotifications = notifications.filter(notification => {
    if (searchTerm) {
      return notification.title.toLowerCase().includes(searchTerm.toLowerCase()) ||
             notification.message.toLowerCase().includes(searchTerm.toLowerCase());
    }
    return true;
  });

  const filteredLoginLogs = loginLogs.filter(log => {
    if (searchTerm) {
      return log.user_email.toLowerCase().includes(searchTerm.toLowerCase()) ||
             log.action.toLowerCase().includes(searchTerm.toLowerCase());
    }
    return true;
  });

  return (
    <div className="min-h-screen bg-gray-50 p-6">
      <div className="max-w-6xl mx-auto">
        {/* Header */}
        <div className="mb-6">
          <h1 className="text-3xl font-bold text-gray-900 mb-2">Notifications & Activity</h1>
          <p className="text-gray-600">Monitor system notifications and user activity logs</p>
        </div>

        {/* Tabs */}
        <div className="bg-white rounded-lg shadow-sm border border-gray-200 mb-6">
          <div className="border-b border-gray-200">
            <nav className="flex space-x-8 px-6">
              <button
                onClick={() => setActiveTab('notifications')}
                className={`py-4 px-1 border-b-2 font-medium text-sm ${
                  activeTab === 'notifications'
                    ? 'border-blue-500 text-blue-600'
                    : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                }`}
              >
                <Bell className="w-4 h-4 inline mr-2" />
                Notifications
              </button>
              <button
                onClick={() => setActiveTab('login_logs')}
                className={`py-4 px-1 border-b-2 font-medium text-sm ${
                  activeTab === 'login_logs'
                    ? 'border-blue-500 text-blue-600'
                    : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                }`}
              >
                <Clock className="w-4 h-4 inline mr-2" />
                Login Activity
              </button>
            </nav>
          </div>

          {/* Filters and Search */}
          <div className="p-6 border-b border-gray-200">
            <div className="flex flex-col sm:flex-row gap-4">
              {/* Search */}
              <div className="flex-1 relative">
                <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 w-4 h-4 text-gray-400" />
                <input
                  type="text"
                  placeholder={activeTab === 'notifications' ? 'Search notifications...' : 'Search login logs...'}
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  className="w-full pl-10 pr-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                />
              </div>

              {/* Filter (only for notifications) */}
              {activeTab === 'notifications' && (
                <div className="relative">
                  <Filter className="absolute left-3 top-1/2 transform -translate-y-1/2 w-4 h-4 text-gray-400" />
                  <select
                    value={filter}
                    onChange={(e) => setFilter(e.target.value as any)}
                    className="pl-10 pr-8 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent appearance-none bg-white"
                  >
                    <option value="all">All Notifications</option>
                    <option value="unread">Unread Only</option>
                    <option value="camera_health">Camera Health</option>
                    <option value="user_activity">User Activity</option>
                  </select>
                </div>
              )}
            </div>
          </div>

          {/* Content */}
          <div className="p-6">
            {loading ? (
              <div className="text-center py-12">
                <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500 mx-auto mb-4"></div>
                <p className="text-gray-500">Loading...</p>
              </div>
            ) : activeTab === 'notifications' ? (
              /* Notifications List */
              <div className="space-y-4">
                {filteredNotifications.length === 0 ? (
                  <div className="text-center py-12">
                    <Bell className="w-16 h-16 mx-auto mb-4 text-gray-300" />
                    <p className="text-gray-500">No notifications found</p>
                  </div>
                ) : (
                  filteredNotifications.map((notification) => (
                    <div
                      key={notification._id}
                      className={`p-4 rounded-lg border transition-colors ${
                        !notification.read 
                          ? 'bg-blue-50 border-blue-200' 
                          : 'bg-white border-gray-200 hover:bg-gray-50'
                      }`}
                      onClick={() => !notification.read && markAsRead(notification._id)}
                    >
                      <div className="flex items-start space-x-4">
                        {/* Icon */}
                        <div className={`flex-shrink-0 p-2 rounded-full ${getPriorityColor(notification.priority)}`}>
                          {getNotificationIcon(notification.type, notification.category)}
                        </div>

                        {/* Content */}
                        <div className="flex-1 min-w-0">
                          <div className="flex items-center justify-between mb-2">
                            <h3 className={`text-lg font-medium ${!notification.read ? 'text-gray-900' : 'text-gray-700'}`}>
                              {notification.title}
                            </h3>
                            <div className="flex items-center space-x-2">
                              <span className={`text-xs px-2 py-1 rounded-full ${getPriorityColor(notification.priority)}`}>
                                {notification.priority}
                              </span>
                              {!notification.read && (
                                <div className="w-2 h-2 bg-blue-500 rounded-full"></div>
                              )}
                            </div>
                          </div>
                          <p className="text-gray-600 mb-3">{notification.message}</p>
                          <div className="flex items-center justify-between text-sm text-gray-500">
                            <span className="capitalize">{notification.category.replace('_', ' ')}</span>
                            <span>{formatTimestamp(notification.timestamp)}</span>
                          </div>
                          
                          {/* Metadata */}
                          {notification.metadata && Object.keys(notification.metadata).length > 0 && (
                            <div className="mt-3 p-3 bg-gray-100 rounded-lg">
                              <h4 className="text-sm font-medium text-gray-700 mb-2">Details:</h4>
                              <div className="text-sm text-gray-600 space-y-1">
                                {Object.entries(notification.metadata).map(([key, value]) => (
                                  <div key={key} className="flex justify-between">
                                    <span className="capitalize">{key.replace('_', ' ')}:</span>
                                    <span className="font-medium">{String(value)}</span>
                                  </div>
                                ))}
                              </div>
                            </div>
                          )}
                        </div>
                      </div>
                    </div>
                  ))
                )}
              </div>
            ) : (
              /* Login Logs List */
              <div className="space-y-4">
                {filteredLoginLogs.length === 0 ? (
                  <div className="text-center py-12">
                    <Clock className="w-16 h-16 mx-auto mb-4 text-gray-300" />
                    <p className="text-gray-500">No login logs found</p>
                  </div>
                ) : (
                  filteredLoginLogs.map((log) => (
                    <div
                      key={log._id}
                      className="p-4 bg-white rounded-lg border border-gray-200 hover:bg-gray-50 transition-colors"
                    >
                      <div className="flex items-center space-x-4">
                        {/* Icon */}
                        <div className={`flex-shrink-0 p-2 rounded-full ${
                          log.action === 'login' 
                            ? 'bg-green-100 text-green-600' 
                            : 'bg-gray-100 text-gray-600'
                        }`}>
                          <User className="w-5 h-5" />
                        </div>

                        {/* Content */}
                        <div className="flex-1 min-w-0">
                          <div className="flex items-center justify-between mb-2">
                            <h3 className="text-lg font-medium text-gray-900">
                              User {log.action === 'login' ? 'Login' : 'Logout'}
                            </h3>
                            <span className={`text-xs px-2 py-1 rounded-full ${
                              log.success 
                                ? 'bg-green-100 text-green-600' 
                                : 'bg-red-100 text-red-600'
                            }`}>
                              {log.success ? 'Success' : 'Failed'}
                            </span>
                          </div>
                          <p className="text-gray-600 mb-3">
                            {log.user_email} {log.action === 'login' ? 'logged in' : 'logged out'}
                          </p>
                          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-sm text-gray-500">
                            <div>
                              <span className="font-medium">Time:</span> {formatTimestamp(log.timestamp)}
                            </div>
                            {log.ip_address && (
                              <div>
                                <span className="font-medium">IP:</span> {log.ip_address}
                              </div>
                            )}
                            {log.user_agent && (
                              <div className="col-span-1 md:col-span-3">
                                <span className="font-medium">User Agent:</span> {log.user_agent}
                              </div>
                            )}
                          </div>
                        </div>
                      </div>
                    </div>
                  ))
                )}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default NotificationsPage;