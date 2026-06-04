/**
 * NotificationCenter Component
 * Manages all notification types: WebSocket, Web Push, and displays notification UI
 */

import React, { useState, useEffect } from 'react';
import { Bell, X, Check, AlertTriangle, Info, Settings } from 'lucide-react';
import { useWebSocketNotifications } from '../hooks/useWebSocketNotifications';
import { useWebPush } from '../hooks/useWebPush';

interface NotificationCenterProps {
    userId: number | null;
    className?: string;
}

interface NotificationItemProps {
    notification: {
        type: string;
        title?: string;
        body?: string;
        data?: any;
        timestamp?: string;
    };
    onDismiss: () => void;
}

const NotificationItem: React.FC<NotificationItemProps> = ({ notification, onDismiss }) => {
    const getIcon = () => {
        switch (notification.type) {
            case 'security_alert':
                return <AlertTriangle className="w-5 h-5 text-red-500" />;
            case 'test':
                return <Info className="w-5 h-5 text-blue-500" />;
            case 'echo':
                return <Check className="w-5 h-5 text-green-500" />;
            default:
                return <Bell className="w-5 h-5 text-gray-500" />;
        }
    };

    const getBgColor = () => {
        switch (notification.type) {
            case 'security_alert':
                return 'bg-red-50 border-red-200';
            case 'test':
                return 'bg-blue-50 border-blue-200';
            case 'echo':
                return 'bg-green-50 border-green-200';
            default:
                return 'bg-gray-50 border-gray-200';
        }
    };

    const formatTimestamp = (timestamp?: string) => {
        if (!timestamp) return '';

        try {
            const date = new Date(timestamp);
            return date.toLocaleTimeString();
        } catch {
            return '';
        }
    };

    return (
        <div className={`p-3 border rounded-lg ${getBgColor()} relative group`}>
            <button
                onClick={onDismiss}
                className="absolute top-2 right-2 opacity-0 group-hover:opacity-100 transition-opacity"
            >
                <X className="w-4 h-4 text-gray-400 hover:text-gray-600" />
            </button>

            <div className="flex items-start space-x-3">
                {getIcon()}
                <div className="flex-1 min-w-0">
                    <h4 className="text-sm font-medium text-gray-900">
                        {notification.title || 'Notification'}
                    </h4>
                    {notification.body && (
                        <p className="text-sm text-gray-600 mt-1">
                            {notification.body}
                        </p>
                    )}
                    {notification.timestamp && (
                        <p className="text-xs text-gray-400 mt-2">
                            {formatTimestamp(notification.timestamp)}
                        </p>
                    )}
                </div>
            </div>
        </div>
    );
};

const NotificationCenter: React.FC<NotificationCenterProps> = ({ userId, className }) => {
    const [isOpen, setIsOpen] = useState(false);
    const [showSettings, setShowSettings] = useState(false);

    // WebSocket notifications
    const {
        isConnected: wsConnected,
        notifications: wsNotifications,
        lastNotification,
        error: wsError,
        clearNotifications
    } = useWebSocketNotifications(userId);

    // Web Push notifications
    const {
        isSupported: pushSupported,
        isSubscribed: pushSubscribed,
        isLoading: pushLoading,
        error: pushError,
        subscribe: subscribePush,
        unsubscribe: unsubscribePush,
        requestPermission
    } = useWebPush(userId || undefined);

    // Show notification indicator when new notification arrives
    const [hasUnread, setHasUnread] = useState(false);

    useEffect(() => {
        if (lastNotification && !isOpen) {
            setHasUnread(true);
        }
    }, [lastNotification, isOpen]);

    useEffect(() => {
        if (isOpen) {
            setHasUnread(false);
        }
    }, [isOpen]);

    const handleToggle = () => {
        setIsOpen(!isOpen);
        setShowSettings(false);
    };

    const handleDismissNotification = (index: number) => {
        // Remove specific notification (you might want to implement this in the hook)
        console.log('Dismiss notification at index:', index);
    };

    const handleTestNotification = async () => {
        try {
            const response = await fetch('/api/notifications/test', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'Authorization': `Bearer ${localStorage.getItem('token')}`
                },
                body: JSON.stringify({
                    title: 'Test Notification',
                    body: 'This is a test notification from C.SENSE',
                    user_ids: []
                })
            });

            if (!response.ok) {
                throw new Error('Failed to send test notification');
            }

            console.log('✅ Test notification sent');
        } catch (error) {
            console.error('❌ Failed to send test notification:', error);
        }
    };

    const handleWebPushToggle = async () => {
        if (pushSubscribed) {
            await unsubscribePush();
        } else {
            await subscribePush();
        }
    };

    if (!userId) {
        return null;
    }

    return (
        <div className={`relative ${className}`}>
            {/* Notification Bell Button */}
            <button
                onClick={handleToggle}
                className="relative p-2 text-gray-600 hover:text-gray-900 focus:outline-none focus:ring-2 focus:ring-blue-500 rounded-full"
            >
                <Bell className="w-6 h-6" />
                {hasUnread && (
                    <span className="absolute -top-1 -right-1 w-3 h-3 bg-red-500 rounded-full"></span>
                )}
                {wsConnected && (
                    <span className="absolute -bottom-1 -right-1 w-2 h-2 bg-green-500 rounded-full"></span>
                )}
            </button>

            {/* Notification Panel */}
            {isOpen && (
                <div className="absolute top-12 right-0 w-96 bg-white border border-gray-200 rounded-lg shadow-lg z-50 max-h-96 overflow-hidden">
                    {/* Header */}
                    <div className="p-4 border-b border-gray-200 flex items-center justify-between">
                        <h3 className="text-lg font-semibold text-gray-900">Notifications</h3>
                        <div className="flex items-center space-x-2">
                            <button
                                onClick={() => setShowSettings(!showSettings)}
                                className="p-1 text-gray-400 hover:text-gray-600 rounded"
                            >
                                <Settings className="w-4 h-4" />
                            </button>
                            <button
                                onClick={() => setIsOpen(false)}
                                className="p-1 text-gray-400 hover:text-gray-600 rounded"
                            >
                                <X className="w-4 h-4" />
                            </button>
                        </div>
                    </div>

                    {/* Settings Panel */}
                    {showSettings && (
                        <div className="p-4 border-b border-gray-200 bg-gray-50">
                            <h4 className="text-sm font-medium text-gray-900 mb-3">Notification Settings</h4>

                            {/* Connection Status */}
                            <div className="space-y-2 mb-4">
                                <div className="flex items-center justify-between text-sm">
                                    <span>WebSocket</span>
                                    <span className={`px-2 py-1 rounded text-xs ${wsConnected ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'
                                        }`}>
                                        {wsConnected ? 'Connected' : 'Disconnected'}
                                    </span>
                                </div>

                                {pushSupported && (
                                    <div className="flex items-center justify-between text-sm">
                                        <span>Browser Push</span>
                                        <button
                                            onClick={handleWebPushToggle}
                                            disabled={pushLoading}
                                            className={`px-2 py-1 rounded text-xs ${pushSubscribed
                                                    ? 'bg-green-100 text-green-800 hover:bg-green-200'
                                                    : 'bg-gray-100 text-gray-800 hover:bg-gray-200'
                                                }`}
                                        >
                                            {pushLoading ? 'Loading...' : pushSubscribed ? 'Enabled' : 'Enable'}
                                        </button>
                                    </div>
                                )}
                            </div>

                            {/* Test Button */}
                            <button
                                onClick={handleTestNotification}
                                className="w-full px-3 py-2 text-sm bg-blue-500 text-white rounded hover:bg-blue-600"
                            >
                                Send Test Notification
                            </button>

                            {/* Errors */}
                            {(wsError || pushError) && (
                                <div className="mt-2 text-xs text-red-600">
                                    {wsError || pushError}
                                </div>
                            )}
                        </div>
                    )}

                    {/* Notifications List */}
                    <div className="max-h-64 overflow-y-auto">
                        {wsNotifications.length > 0 ? (
                            <div className="p-2 space-y-2">
                                {wsNotifications.map((notification, index) => (
                                    <NotificationItem
                                        key={index}
                                        notification={notification}
                                        onDismiss={() => handleDismissNotification(index)}
                                    />
                                ))}
                                <div className="pt-2 text-center">
                                    <button
                                        onClick={clearNotifications}
                                        className="text-sm text-gray-500 hover:text-gray-700"
                                    >
                                        Clear All
                                    </button>
                                </div>
                            </div>
                        ) : (
                            <div className="p-4 text-center text-gray-500">
                                <Bell className="w-8 h-8 mx-auto mb-2 text-gray-400" />
                                <p className="text-sm">No notifications yet</p>
                            </div>
                        )}
                    </div>
                </div>
            )}
        </div>
    );
};

export default NotificationCenter;