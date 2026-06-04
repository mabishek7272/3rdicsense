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

const Notifications: React.FC = () => {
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

      const controller = new AbortController();
      const timeoutId = setTimeout(() => controller.abort(), 10000); // 10 second timeout

      const response = await fetch(`/api/notifications?${params}`, {
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        signal: controller.signal
      });

      clearTimeout(timeoutId);

      if (response.ok) {
        const data = await response.json();
        setNotifications(data.notifications || []);
      } else {
        console.error('Failed to fetch notifications:', response.status);
        setNotifications([]);
      }
    } catch (error) {
      console.error('Error fetching notifications:', error);
      setNotifications([]);
    } finally {
      setLoading(false);
    }
  };

  const fetchLoginLogs = async () => {
    try {
      setLoading(true);
      const token = localStorage.getItem('csense_auth_token');
      
      const controller = new AbortController();
      const timeoutId = setTimeout(() => controller.abort(), 10000); // 10 second timeout
      
      const response = await fetch('/api/admin/login-logs?limit=100', {
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        signal: controller.signal
      });

      clearTimeout(timeoutId);

      if (response.ok) {
        const data = await response.json();
        setLoginLogs(data.logs || []);
      } else {
        console.error('Failed to fetch login logs:', response.status);
        setLoginLogs([]);
      }
    } catch (error) {
      console.error('Error fetching login logs:', error);
      setLoginLogs([]);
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
    const loadData = async () => {
      if (activeTab === 'notifications') {
        await fetchNotifications();
      } else {
        await fetchLoginLogs();
      }
    };
    loadData();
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
        return 'text-red-400 bg-red-500/20 shadow-[0_0_15px_rgba(239,68,68,0.2)] border border-red-500/30';
      case 'high':
        return 'text-orange-400 bg-orange-500/20 shadow-[0_0_15px_rgba(249,115,22,0.2)] border border-orange-500/30';
      default:
        return 'text-blue-400 bg-blue-500/20 shadow-[0_0_15px_rgba(59,130,246,0.2)] border border-blue-500/30';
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
    <div className="min-h-screen p-6 relative">
      <div className="max-w-7xl mx-auto relative z-10 w-full">
        {/* Header */}
        <div className="mb-8 relative z-10">
          <h1 className="text-3xl font-bold mb-2 text-white flex items-center gap-3 tracking-tight">
            <Bell className="w-8 h-8 text-blue-400 drop-shadow-[0_0_8px_rgba(96,165,250,0.5)]" />
            Notifications & Activity
          </h1>
          <p className="text-blue-100/70 font-light pl-11">Monitor system notifications and user activity logs</p>
        </div>

        {/* Tabs */}
        <div className="rounded-2xl border border-white/10 mb-6 bg-white/5 backdrop-blur-xl shadow-2xl overflow-hidden relative z-10">
          <div className="border-b border-white/10 bg-[#0B0B0F]/50">
            <nav className="flex space-x-8 px-6">
              <button
                onClick={() => setActiveTab('notifications')}
                className={`py-4 px-2 border-b-2 font-medium text-sm transition-all ${
                  activeTab === 'notifications'
                    ? 'border-blue-500 text-blue-400 drop-shadow-[0_0_8px_rgba(96,165,250,0.5)]'
                    : 'border-transparent text-gray-400 hover:text-gray-200 hover:border-white/20'
                }`}
              >
                <Bell className="w-4 h-4 inline mr-2" />
                Notifications
              </button>
              <button
                onClick={() => setActiveTab('login_logs')}
                className={`py-4 px-2 border-b-2 font-medium text-sm transition-all ${
                  activeTab === 'login_logs'
                    ? 'border-blue-500 text-blue-400 drop-shadow-[0_0_8px_rgba(96,165,250,0.5)]'
                    : 'border-transparent text-gray-400 hover:text-gray-200 hover:border-white/20'
                }`}
              >
                <Clock className="w-4 h-4 inline mr-2" />
                Login Activity
              </button>
            </nav>
          </div>

          {/* Filters and Search */}
          <div className="p-6 border-b border-white/10 bg-[#0B0B0F]/30">
            <div className="flex flex-col sm:flex-row gap-4">
              {/* Search */}
              <div className="flex-1 relative">
                <Search className="absolute left-4 top-1/2 transform -translate-y-1/2 w-4 h-4 text-gray-500" />
                <input
                  type="text"
                  placeholder={activeTab === 'notifications' ? 'Search notifications...' : 'Search login logs...'}
                  value={searchTerm}
                  onChange={(e) => setSearchTerm(e.target.value)}
                  className="w-full pl-11 pr-4 py-3 border border-white/10 rounded-xl focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent bg-black/40 text-white placeholder-gray-500 font-light transition-all"
                />
              </div>

              {/* Filter (only for notifications) */}
              {activeTab === 'notifications' && (
                <div className="relative">
                  <Filter className="absolute left-4 top-1/2 transform -translate-y-1/2 w-4 h-4 text-gray-500" />
                  <select
                    value={filter}
                    onChange={(e) => setFilter(e.target.value as any)}
                    className="pl-11 pr-10 py-3 border border-white/10 rounded-xl focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent appearance-none bg-black/40 text-white font-light transition-all cursor-pointer min-w-[200px]"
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
              <div className="text-center py-16">
                <div className="animate-spin rounded-full h-10 w-10 border-b-2 border-blue-400 mx-auto mb-4 drop-shadow-[0_0_8px_rgba(96,165,250,0.5)]"></div>
                <p className="text-gray-400 font-light tracking-wide">Loading data...</p>
              </div>
            ) : activeTab === 'notifications' ? (
              /* Notifications List */
              <div className="space-y-4">
                {filteredNotifications.length === 0 ? (
                  <div className="text-center py-16 bg-black/20 rounded-2xl border border-white/5">
                    <Bell className="w-16 h-16 mx-auto mb-4 text-white/20" />
                    <p className="text-gray-400 font-light">No notifications found</p>
                  </div>
                ) : (
                  filteredNotifications.map((notification) => (
                    <div
                      key={notification._id}
                      className={`p-5 rounded-2xl border transition-all cursor-pointer hover:shadow-lg ${
                        !notification.read 
                          ? 'bg-blue-500/10 border-blue-500/30 hover:bg-blue-500/20' 
                          : 'bg-black/20 border-white/5 hover:bg-white/5'
                      }`}
                      onClick={() => !notification.read && markAsRead(notification._id)}
                    >
                      <div className="flex items-start space-x-4">
                        {/* Icon */}
                        <div className={`flex-shrink-0 p-3 rounded-xl ${getPriorityColor(notification.priority)}`}>
                          {getNotificationIcon(notification.type, notification.category)}
                        </div>

                        {/* Content */}
                        <div className="flex-1 min-w-0 pt-1">
                          <div className="flex items-center justify-between mb-2">
                            <h3 className={`text-lg font-medium tracking-tight ${!notification.read ? 'text-white' : 'text-gray-300'}`}>
                              {notification.title}
                            </h3>
                            <div className="flex items-center space-x-3">
                              <span className={`text-xs px-3 py-1 font-medium rounded-full ${getPriorityColor(notification.priority)}`}>
                                {notification.priority}
                              </span>
                              {!notification.read && (
                                <div className="w-2.5 h-2.5 bg-blue-500 rounded-full shadow-[0_0_8px_rgba(59,130,246,0.8)]"></div>
                              )}
                            </div>
                          </div>
                          <p className="mb-4 text-blue-100/70 font-light leading-relaxed">{notification.message}</p>
                          <div className="flex items-center justify-between text-sm text-gray-500 font-mono">
                            <span className="capitalize px-2 py-0.5 rounded-md bg-white/5 border border-white/5">{notification.category.replace('_', ' ')}</span>
                            <span>{formatTimestamp(notification.timestamp)}</span>
                          </div>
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
                  <div className="text-center py-16 bg-black/20 rounded-2xl border border-white/5">
                    <Clock className="w-16 h-16 mx-auto mb-4 text-white/20" />
                    <p className="text-gray-400 font-light">No login logs found</p>
                  </div>
                ) : (
                  filteredLoginLogs.map((log) => (
                    <div
                      key={log._id}
                      className="p-5 rounded-2xl border transition-all bg-black/20 border-white/5 hover:bg-white/5 hover:shadow-lg"
                    >
                      <div className="flex items-center space-x-4">
                        {/* Icon */}
                        <div className={`flex-shrink-0 p-3 rounded-xl shadow-[0_0_15px_currentColor] border ${
                          log.action === 'login' 
                            ? 'bg-green-500/20 text-green-400 shadow-[0_0_15px_rgba(34,197,94,0.15)] border-green-500/30' 
                            : 'bg-white/10 text-gray-400 shadow-transparent border-white/20'
                        }`}>
                          <User className="w-5 h-5 flex-shrink-0" />
                        </div>

                        {/* Content */}
                        <div className="flex-1 min-w-0">
                          <div className="flex items-center justify-between mb-2">
                            <h3 className="text-lg font-medium text-white tracking-tight">
                              User {log.action === 'login' ? 'Login' : 'Logout'}
                            </h3>
                            <span className={`text-xs px-3 py-1 font-medium rounded-full border ${
                              log.success 
                                ? 'bg-green-500/10 text-green-400 border-green-500/30' 
                                : 'bg-red-500/10 text-red-400 border-red-500/30'
                            }`}>
                              {log.success ? 'Success' : 'Failed'}
                            </span>
                          </div>
                          <p className="mb-3 text-blue-100/70 font-light">
                            {log.user_email} {log.action === 'login' ? 'logged in' : 'logged out'}
                          </p>
                          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-sm text-gray-500 font-mono">
                            <div>
                              <span className="text-gray-400">Time:</span> {formatTimestamp(log.timestamp)}
                            </div>
                            {log.ip_address && (
                              <div>
                                <span className="text-gray-400">IP:</span> {log.ip_address}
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

export default Notifications;