import { useState, useEffect } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from './ui/card';
import { Button } from './ui/button';
import { Badge } from './ui/badge';
import { Input } from './ui/input';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from './ui/select';
import {
  Settings,
  Camera,
  Shield,
  CheckCircle,
  XCircle,
  Clock,
  Search,
  X,
  User,
  Phone,
  MapPin,
  Building,
  Home
} from 'lucide-react';

interface SystemNotification {
  id: string;
  type: 'info' | 'warning' | 'error' | 'success';
  title: string;
  message: string;
  timestamp: string;
  source: string;
  priority: 'low' | 'medium' | 'high' | 'critical';
  read: boolean;
  userDetails?: {
    name?: string;
    email?: string;
    phone?: string;
    entity?: string;
    entityType?: string;
    address?: string;
  };
}

interface SystemNotificationsProps {
  systemNotifications?: SystemNotification[];
  onUpdateNotifications?: (notifications: SystemNotification[]) => void;
}

export function SystemNotifications({ 
  systemNotifications = [], 
  onUpdateNotifications 
}: SystemNotificationsProps) {
  const [searchTerm, setSearchTerm] = useState('');
  const [priorityFilter, setPriorityFilter] = useState('all');
  const [timeRangeFilter, setTimeRangeFilter] = useState('all');

  // Mock system notifications
  const [mockNotifications] = useState<SystemNotification[]>([
    {
      id: '1',
      type: 'success',
      title: 'Agent Paired Successfully',
      message: 'Agent WGN54S has been successfully paired and is now active. 2 cameras detected and configured.',
      timestamp: new Date(Date.now() - 10 * 60 * 1000).toISOString(),
      source: 'Agent Management',
      priority: 'medium',
      read: false,
      userDetails: {
        name: 'John Doe',
        email: 'john@example.com',
        phone: '+1234567890'
      }
    },
    {
      id: '2',
      type: 'info',
      title: 'Pair Code Generated',
      message: 'New pair code ABC123 generated for agent pairing. Code expires in 10 minutes.',
      timestamp: new Date(Date.now() - 30 * 60 * 1000).toISOString(),
      source: 'Agent Setup',
      priority: 'low',
      read: false
    },
    {
      id: '3',
      type: 'success',
      title: 'Camera Added Successfully',
      message: 'RTSP Camera (192.168.1.12) has been added to your camera list and is ready for detection.',
      timestamp: new Date(Date.now() - 1 * 60 * 60 * 1000).toISOString(),
      source: 'Camera Setup',
      priority: 'medium',
      read: true
    },
    {
      id: '4',
      type: 'info',
      title: 'User Profile Updated',
      message: 'Profile information has been successfully updated with new organization details.',
      timestamp: new Date(Date.now() - 2 * 60 * 60 * 1000).toISOString(),
      source: 'User Management',
      priority: 'low',
      read: true,
      userDetails: {
        name: 'Jane Smith',
        email: 'jane@company.com',
        entity: 'Tech Corp',
        entityType: 'organization',
        address: '123 Tech Street, Silicon Valley'
      }
    }
  ]);

  // Combine system notifications with mock notifications
  const allNotifications = [...systemNotifications, ...mockNotifications];

  // Filter notifications
  const filteredNotifications = allNotifications.filter(notification => {
    const matchesSearch = notification.title.toLowerCase().includes(searchTerm.toLowerCase()) ||
      notification.message.toLowerCase().includes(searchTerm.toLowerCase()) ||
      notification.source.toLowerCase().includes(searchTerm.toLowerCase());

    const matchesPriority = priorityFilter === 'all' ||
      (priorityFilter === 'critical' && notification.priority === 'critical') ||
      (priorityFilter === 'high' && (notification.priority === 'critical' || notification.priority === 'high')) ||
      (priorityFilter === 'medium' && (notification.priority === 'critical' || notification.priority === 'high' || notification.priority === 'medium'));

    const notificationDate = new Date(notification.timestamp);
    const now = new Date();
    const hoursDiff = (now.getTime() - notificationDate.getTime()) / (1000 * 60 * 60);
    const matchesTimeRange = timeRangeFilter === 'all' ||
      (timeRangeFilter === '1h' && hoursDiff <= 1) ||
      (timeRangeFilter === '24h' && hoursDiff <= 24) ||
      (timeRangeFilter === '7d' && hoursDiff <= 168);

    return matchesSearch && matchesPriority && matchesTimeRange;
  });

  const getNotificationIcon = (source: string, type: string) => {
    if (source.includes('Agent')) return <Shield className="h-4 w-4" />;
    if (source.includes('Camera')) return <Camera className="h-4 w-4" />;
    if (source.includes('User')) return <User className="h-4 w-4" />;
    if (source.includes('Setup')) return <Settings className="h-4 w-4" />;
    
    switch (type) {
      case 'error': return <XCircle className="h-4 w-4" />;
      case 'success': return <CheckCircle className="h-4 w-4" />;
      default: return <Settings className="h-4 w-4" />;
    }
  };

  const getNotificationColor = (type: string, priority: string) => {
    if (priority === 'critical') return 'border-red-600 bg-red-500/10 text-red-400';
    if (priority === 'high') return 'border-orange-500 bg-orange-500/10 text-orange-400';
    
    switch (type) {
      case 'error': return 'border-red-500 bg-red-500/10 text-red-400';
      case 'success': return 'border-green-500 bg-green-500/10 text-green-400';
      case 'warning': return 'border-orange-500 bg-orange-500/10 text-orange-400';
      default: return 'border-blue-500 bg-blue-500/10 text-blue-400';
    }
  };

  const getPriorityBadge = (priority: string) => {
    const colors = {
      critical: 'bg-red-600 text-white',
      high: 'bg-red-500 text-white',
      medium: 'bg-orange-500 text-white',
      low: 'bg-gray-600 text-white'
    };

    return (
      <Badge className={`text-xs ${colors[priority as keyof typeof colors]}`}>
        {priority.charAt(0).toUpperCase() + priority.slice(1)}
      </Badge>
    );
  };

  const formatTimestamp = (timestamp: string) => {
    const date = new Date(timestamp);
    const now = new Date();
    const diffMs = now.getTime() - date.getTime();
    const diffHours = Math.floor(diffMs / (1000 * 60 * 60));
    const diffDays = Math.floor(diffHours / 24);

    if (diffHours < 1) {
      const diffMinutes = Math.floor(diffMs / (1000 * 60));
      return `${diffMinutes}m ago`;
    } else if (diffHours < 24) {
      return `${diffHours}h ago`;
    } else if (diffDays < 7) {
      return `${diffDays}d ago`;
    } else {
      return date.toLocaleDateString();
    }
  };

  const markAsRead = (notificationId: string) => {
    if (systemNotifications.some(n => n.id === notificationId)) {
      const updatedNotifications = systemNotifications.map(n =>
        n.id === notificationId ? { ...n, read: true } : n
      );
      onUpdateNotifications?.(updatedNotifications);
    }
  };

  const deleteNotification = (notificationId: string) => {
    if (systemNotifications.some(n => n.id === notificationId)) {
      const updatedNotifications = systemNotifications.filter(n => n.id !== notificationId);
      onUpdateNotifications?.(updatedNotifications);
    }
  };

  const unreadCount = allNotifications.filter(n => !n.read).length;

  return (
    <div className="p-4 md:p-6 space-y-4 md:space-y-6 bg-gray-950 min-h-screen">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-white text-lg md:text-2xl mb-2 hidden md:block">System Notifications</h1>
          <p className="text-gray-400 hidden md:block">Monitor system events, camera setup, and user activities</p>
        </div>
        <div className="flex items-center gap-2">
          <Badge variant="outline" className="text-blue-400 border-blue-500">
            {unreadCount} Unread
          </Badge>
        </div>
      </div>

      {/* Stats */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <Card className="bg-gray-900 border-gray-800">
          <CardContent className="p-4 text-center">
            <div className="text-2xl text-white mb-1">{filteredNotifications.length}</div>
            <div className="text-sm text-gray-400">Total</div>
          </CardContent>
        </Card>
        <Card className="bg-gray-900 border-gray-800">
          <CardContent className="p-4 text-center">
            <div className="text-2xl text-blue-400 mb-1">{unreadCount}</div>
            <div className="text-sm text-gray-400">Unread</div>
          </CardContent>
        </Card>
        <Card className="bg-gray-900 border-gray-800">
          <CardContent className="p-4 text-center">
            <div className="text-2xl text-green-400 mb-1">
              {allNotifications.filter(n => n.type === 'success').length}
            </div>
            <div className="text-sm text-gray-400">Success</div>
          </CardContent>
        </Card>
        <Card className="bg-gray-900 border-gray-800">
          <CardContent className="p-4 text-center">
            <div className="text-2xl text-orange-400 mb-1">
              {allNotifications.filter(n => n.userDetails).length}
            </div>
            <div className="text-sm text-gray-400">With User Info</div>
          </CardContent>
        </Card>
      </div>

      {/* Search and Filters */}
      <div className="flex flex-col md:flex-row gap-4">
        <div className="relative flex-1">
          <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-gray-400" />
          <Input
            placeholder="Search notifications..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="bg-gray-800 border-gray-700 text-white pl-10"
          />
        </div>
        <Select value={priorityFilter} onValueChange={setPriorityFilter}>
          <SelectTrigger className="w-full md:w-40 bg-gray-800 border-gray-700 text-white">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All Priorities</SelectItem>
            <SelectItem value="critical">Critical</SelectItem>
            <SelectItem value="high">High & Above</SelectItem>
            <SelectItem value="medium">Medium & Above</SelectItem>
          </SelectContent>
        </Select>
        <Select value={timeRangeFilter} onValueChange={setTimeRangeFilter}>
          <SelectTrigger className="w-full md:w-40 bg-gray-800 border-gray-700 text-white">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All Time</SelectItem>
            <SelectItem value="1h">Last Hour</SelectItem>
            <SelectItem value="24h">Last 24 Hours</SelectItem>
            <SelectItem value="7d">Last 7 Days</SelectItem>
          </SelectContent>
        </Select>
      </div>

      {/* Notifications List */}
      <div className="space-y-3">
        {filteredNotifications.length === 0 ? (
          <Card className="bg-gray-900 border-gray-800">
            <CardContent className="p-8 text-center">
              <Settings className="h-12 w-12 text-gray-600 mx-auto mb-4" />
              <p className="text-gray-400">No system notifications found</p>
            </CardContent>
          </Card>
        ) : (
          filteredNotifications.map((notification) => (
            <Card
              key={notification.id}
              className={`border-l-4 transition-all ${getNotificationColor(notification.type, notification.priority)
                } ${!notification.read ? 'bg-gray-900/50' : 'bg-gray-900/30'} border-r border-t border-b border-gray-800`}
            >
              <CardContent className="p-4">
                <div className="flex items-start justify-between">
                  <div className="flex items-start gap-3 flex-1">
                    <div className={`p-2 rounded-full ${notification.read ? 'bg-gray-800' : 'bg-gray-700'}`}>
                      {getNotificationIcon(notification.source, notification.type)}
                    </div>
                    <div className="flex-1">
                      <div className="flex items-center gap-2 mb-1">
                        <h3 className={`${!notification.read ? 'text-white' : 'text-gray-300'}`}>
                          {notification.title}
                        </h3>
                        {!notification.read && (
                          <div className="h-2 w-2 bg-blue-500 rounded-full" />
                        )}
                      </div>
                      <p className="text-gray-400 text-sm mb-2">{notification.message}</p>
                      
                      {/* User Details */}
                      {notification.userDetails && (
                        <div className="bg-gray-800/50 rounded-lg p-3 mb-2 space-y-1">
                          <div className="flex items-center gap-2 text-xs">
                            <User className="h-3 w-3 text-blue-400" />
                            <span className="text-blue-400">User Details:</span>
                          </div>
                          <div className="grid grid-cols-1 md:grid-cols-2 gap-1 text-xs text-gray-300 ml-5">
                            <div className="flex items-center gap-1">
                              <span className="text-gray-500">Name:</span> {notification.userDetails.name}
                            </div>
                            <div className="flex items-center gap-1">
                              <span className="text-gray-500">Email:</span> {notification.userDetails.email}
                            </div>
                            {notification.userDetails.phone && (
                              <div className="flex items-center gap-1">
                                <Phone className="h-3 w-3 text-gray-500" />
                                <span className="text-gray-500">Phone:</span> {notification.userDetails.phone}
                              </div>
                            )}
                            {notification.userDetails.entity && (
                              <div className="flex items-center gap-1">
                                {notification.userDetails.entityType === 'organization' ?
                                  <Building className="h-3 w-3 text-gray-500" /> :
                                  <Home className="h-3 w-3 text-gray-500" />
                                }
                                <span className="text-gray-500">Entity:</span> {notification.userDetails.entity}
                              </div>
                            )}
                            {notification.userDetails.address && (
                              <div className="flex items-center gap-1 md:col-span-2">
                                <MapPin className="h-3 w-3 text-gray-500" />
                                <span className="text-gray-500">Address:</span> {notification.userDetails.address}
                              </div>
                            )}
                          </div>
                        </div>
                      )}

                      <div className="flex items-center justify-between">
                        <div className="flex items-center gap-2">
                          {getPriorityBadge(notification.priority)}
                          <Badge variant="outline" className="text-xs">
                            {notification.source}
                          </Badge>
                        </div>
                        <div className="flex items-center gap-2 text-gray-500 text-xs">
                          <Clock className="h-3 w-3" />
                          {formatTimestamp(notification.timestamp)}
                        </div>
                      </div>
                    </div>
                  </div>

                  {systemNotifications.some(n => n.id === notification.id) && (
                    <Button
                      size="sm"
                      variant="ghost"
                      onClick={(e) => {
                        e.stopPropagation();
                        deleteNotification(notification.id);
                      }}
                      className="text-gray-500 hover:text-red-400"
                    >
                      <X className="h-4 w-4" />
                    </Button>
                  )}
                </div>
              </CardContent>
            </Card>
          ))
        )}
      </div>
    </div>
  );
}