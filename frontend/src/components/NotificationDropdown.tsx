import { useState, useRef, useEffect } from 'react';
import { Bell, X, AlertTriangle, Info, CheckCircle, AlertCircle } from 'lucide-react';
import { Button } from './ui/button';
import { Badge } from './ui/badge';
import { Card, CardContent } from './ui/card';

interface Notification {
    id: string;
    type: 'alert' | 'info' | 'success' | 'warning';
    title: string;
    message: string;
    timestamp: string;
    read: boolean;
    priority: 'low' | 'medium' | 'high';
}

interface NotificationDropdownProps {
    notifications: Notification[];
    onMarkAsRead: (id: string) => void;
    onMarkAllAsRead: () => void;
    onDeleteNotification: (id: string) => void;
    onNavigateToAlerts?: () => void;
    darkMode?: boolean; // Add darkMode prop
}

const getNotificationIcon = (type: string) => {
    switch (type) {
        case 'alert':
            return <AlertTriangle className="h-4 w-4 text-red-400" />;
        case 'warning':
            return <AlertCircle className="h-4 w-4 text-yellow-400" />;
        case 'success':
            return <CheckCircle className="h-4 w-4 text-green-400" />;
        case 'info':
        default:
            return <Info className="h-4 w-4 text-blue-400" />;
    }
};

const getPriorityColor = (priority: string) => {
    switch (priority) {
        case 'high':
            return 'bg-red-500';
        case 'medium':
            return 'bg-yellow-500';
        case 'low':
        default:
            return 'bg-green-500';
    }
};

const formatTimestamp = (timestamp: string) => {
    const date = new Date(timestamp);
    const now = new Date();
    const diffInMinutes = Math.floor((now.getTime() - date.getTime()) / (1000 * 60));

    if (diffInMinutes < 1) return 'Just now';
    if (diffInMinutes < 60) return `${diffInMinutes}m ago`;
    if (diffInMinutes < 1440) return `${Math.floor(diffInMinutes / 60)}h ago`;
    return `${Math.floor(diffInMinutes / 1440)}d ago`;
};

export function NotificationDropdown({
    notifications,
    onMarkAsRead,
    onMarkAllAsRead,
    onDeleteNotification,
    onNavigateToAlerts,
    darkMode = false
}: NotificationDropdownProps) {
    const [isOpen, setIsOpen] = useState(false);
    const dropdownRef = useRef<HTMLDivElement>(null);

    const unreadCount = notifications.filter(n => !n.read).length;
    const criticalCount = notifications.filter(n => !n.read && (n.type === 'alert' || n.priority === 'high')).length;
    const recentNotifications = notifications.slice(0, 5); // Last 5 notifications

    // Close dropdown when clicking outside
    useEffect(() => {
        const handleClickOutside = (event: MouseEvent) => {
            if (dropdownRef.current && !dropdownRef.current.contains(event.target as Node)) {
                setIsOpen(false);
            }
        };

        document.addEventListener('mousedown', handleClickOutside);
        return () => document.removeEventListener('mousedown', handleClickOutside);
    }, []);

    const handleNotificationClick = (notification: Notification) => {
        if (!notification.read) {
            onMarkAsRead(notification.id);
        }

        // If it's a critical alert notification, navigate to alerts page
        if (notification.type === 'alert' || notification.priority === 'high') {
            setIsOpen(false);
            onNavigateToAlerts?.();
        }
    };

    return (
        <div className="relative" ref={dropdownRef}>
            {/* Notification Bell Icon */}
            <Button
                variant="ghost"
                size="sm"
                onClick={() => setIsOpen(!isOpen)}
                className={`relative p-3 ${darkMode ? 'text-white bg-blue-500 hover:bg-blue-600' : 'text-white bg-blue-500 hover:bg-blue-600'} rounded-lg transition-colors`}
            >
                <Bell className="h-6 w-6 text-white" />
                {unreadCount > 0 && (
                    <Badge
                        variant="destructive"
                        className="absolute -top-1 -right-1 h-5 min-w-5 text-xs p-0 flex items-center justify-center"
                    >
                        {unreadCount > 99 ? '99+' : unreadCount}
                    </Badge>
                )}
            </Button>

            {/* Notification Dropdown */}
            {isOpen && (
                <Card className={`absolute top-full right-0 mt-2 w-80 ${darkMode ? 'bg-gray-900 border-gray-700' : 'bg-white border-gray-200'} shadow-2xl z-50 max-h-96 overflow-hidden`}>
                    <CardContent className="p-0">
                        {/* Header */}
                        <div className={`flex items-center justify-between p-4 border-b ${darkMode ? 'border-gray-700' : 'border-gray-200'}`}>
                            <div className="flex items-center gap-2">
                                <Bell className={`h-4 w-4 ${darkMode ? 'text-gray-400' : 'text-gray-500'}`} />
                                <span className={`${darkMode ? 'text-white' : 'text-gray-800'} font-medium`}>Notifications</span>
                                {unreadCount > 0 && (
                                    <Badge variant="secondary" className="text-xs">
                                        {unreadCount} new
                                    </Badge>
                                )}
                            </div>
                            {unreadCount > 0 && (
                                <Button
                                    variant="ghost"
                                    size="sm"
                                    onClick={onMarkAllAsRead}
                                    className={`text-xs ${darkMode ? 'text-blue-400 hover:text-blue-300' : 'text-blue-500 hover:text-blue-600'} p-1 h-auto`}
                                >
                                    Mark all read
                                </Button>
                            )}
                        </div>

                        {/* Notifications List */}
                        <div className="max-h-80 overflow-y-auto">
                            {recentNotifications.length === 0 ? (
                                <div className={`p-6 text-center ${darkMode ? 'text-gray-400' : 'text-gray-500'}`}>
                                    <Bell className="h-8 w-8 mx-auto mb-2 opacity-50" />
                                    <p className="text-sm">No notifications yet</p>
                                </div>
                            ) : (
                                <div className={`divide-y ${darkMode ? 'divide-gray-700' : 'divide-gray-200'}`}>
                                    {recentNotifications.map((notification) => (
                                        <div
                                            key={notification.id}
                                            onClick={() => handleNotificationClick(notification)}
                                            className={`p-4 ${darkMode
                                                    ? `hover:bg-gray-800 ${!notification.read ? 'bg-gray-800/50' : ''}`
                                                    : `hover:bg-gray-100 ${!notification.read ? 'bg-gray-100/80' : ''}`
                                                } transition-colors cursor-pointer relative`}
                                        >
                                            {/* Priority indicator */}
                                            <div className={`absolute left-0 top-0 bottom-0 w-1 ${getPriorityColor(notification.priority)}`} />

                                            <div className="flex items-start gap-3 ml-2">
                                                <div className="flex-shrink-0 mt-1">
                                                    {getNotificationIcon(notification.type)}
                                                </div>

                                                <div className="flex-1 min-w-0">
                                                    <div className="flex items-start justify-between gap-2">
                                                        <div className="flex-1">
                                                            <p className={`text-sm font-medium ${darkMode
                                                                    ? notification.read ? 'text-gray-300' : 'text-white'
                                                                    : notification.read ? 'text-gray-600' : 'text-gray-800'
                                                                }`}>
                                                                {notification.title}
                                                            </p>
                                                            <p className={`text-xs ${darkMode ? 'text-gray-400' : 'text-gray-500'} mt-1 line-clamp-2`}>
                                                                {notification.message}
                                                            </p>
                                                            <p className={`text-xs ${darkMode ? 'text-gray-500' : 'text-gray-400'} mt-2`}>
                                                                {formatTimestamp(notification.timestamp)}
                                                            </p>
                                                        </div>

                                                        <div className="flex items-center gap-1">
                                                            {!notification.read && (
                                                                <div className="w-2 h-2 bg-blue-500 rounded-full flex-shrink-0" />
                                                            )}
                                                            <Button
                                                                variant="ghost"
                                                                size="sm"
                                                                onClick={(e) => {
                                                                    e.stopPropagation();
                                                                    onDeleteNotification(notification.id);
                                                                }}
                                                                className={`p-1 h-auto ${darkMode ? 'text-gray-500 hover:text-red-400' : 'text-gray-400 hover:text-red-500'} opacity-0 group-hover:opacity-100 transition-opacity`}
                                                            >
                                                                <X className="h-3 w-3" />
                                                            </Button>
                                                        </div>
                                                    </div>
                                                </div>
                                            </div>
                                        </div>
                                    ))}
                                </div>
                            )}
                        </div>

                        {/* Footer */}
                        {recentNotifications.length > 0 && (
                            <div className={`p-3 border-t ${darkMode ? 'border-gray-700 bg-gray-800/50' : 'border-gray-200 bg-gray-50'}`}>
                                <Button
                                    variant="ghost"
                                    size="sm"
                                    onClick={() => {
                                        setIsOpen(false);
                                        onNavigateToAlerts?.();
                                    }}
                                    className={`w-full text-xs transition-colors ${criticalCount > 0
                                            ? darkMode
                                                ? 'text-red-400 hover:text-red-300 hover:bg-red-900/20'
                                                : 'text-red-500 hover:text-red-600 hover:bg-red-50'
                                            : darkMode
                                                ? 'text-gray-400 hover:text-white'
                                                : 'text-gray-500 hover:text-gray-700'
                                        }`}
                                >
                                    {criticalCount > 0
                                        ? `View ${criticalCount} critical alert${criticalCount > 1 ? 's' : ''}`
                                        : 'View all alerts'
                                    }
                                </Button>
                            </div>
                        )}
                    </CardContent>
                </Card>
            )}
        </div>
    );
}
