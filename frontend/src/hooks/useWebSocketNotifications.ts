/**
 * React Hook for WebSocket Notifications
 * Handles real-time notification delivery via WebSocket
 */

import { useState, useEffect, useCallback, useRef } from 'react';

interface NotificationData {
    type: string;
    title?: string;
    body?: string;
    data?: any;
    timestamp?: string;
}

interface UseWebSocketNotificationsReturn {
    isConnected: boolean;
    lastNotification: NotificationData | null;
    notifications: NotificationData[];
    error: string | null;
    connect: () => void;
    disconnect: () => void;
    sendMessage: (message: any) => void;
    clearNotifications: () => void;
}

export const useWebSocketNotifications = (
    userId: number | null,
    maxNotifications: number = 50
): UseWebSocketNotificationsReturn => {
    const [isConnected, setIsConnected] = useState(false);
    const [lastNotification, setLastNotification] = useState<NotificationData | null>(null);
    const [notifications, setNotifications] = useState<NotificationData[]>([]);
    const [error, setError] = useState<string | null>(null);

    const wsRef = useRef<WebSocket | null>(null);
    const reconnectTimeoutRef = useRef<NodeJS.Timeout | null>(null);
    const reconnectAttempts = useRef(0);
    const maxReconnectAttempts = 5;

    // WebSocket URL
    const getWebSocketUrl = useCallback(() => {
        if (!userId) return null;

        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const host = window.location.host;
        return `${protocol}//${host}/api/notifications/ws/${userId}`;
    }, [userId]);

    // Connect to WebSocket
    const connect = useCallback(() => {
        if (!userId || wsRef.current?.readyState === WebSocket.CONNECTING) {
            return;
        }

        const wsUrl = getWebSocketUrl();
        if (!wsUrl) return;

        try {
            setError(null);
            console.log(`🔌 Connecting to WebSocket: ${wsUrl}`);

            const ws = new WebSocket(wsUrl);
            wsRef.current = ws;

            ws.onopen = () => {
                console.log('✅ WebSocket connected');
                setIsConnected(true);
                setError(null);
                reconnectAttempts.current = 0;
            };

            ws.onmessage = (event) => {
                try {
                    const data: NotificationData = JSON.parse(event.data);
                    console.log('📬 WebSocket notification received:', data);

                    setLastNotification(data);

                    setNotifications(prev => {
                        const updated = [data, ...prev].slice(0, maxNotifications);
                        return updated;
                    });

                    // Show browser notification for important alerts
                    if (data.type === 'security_alert' && Notification.permission === 'granted') {
                        new Notification(data.title || 'Security Alert', {
                            body: data.body,
                            icon: '/favicon.ico',
                            tag: `ws-${data.data?.camera_id || Date.now()}`,
                            requireInteraction: true
                        });
                    }

                } catch (err) {
                    console.error('❌ Error parsing WebSocket message:', err);
                }
            };

            ws.onclose = (event) => {
                console.log('🔌 WebSocket disconnected:', event.code, event.reason);
                setIsConnected(false);
                wsRef.current = null;

                // Attempt to reconnect unless it was a manual disconnect
                if (event.code !== 1000 && reconnectAttempts.current < maxReconnectAttempts) {
                    const delay = Math.pow(2, reconnectAttempts.current) * 1000; // Exponential backoff
                    console.log(`🔄 Reconnecting in ${delay}ms... (attempt ${reconnectAttempts.current + 1})`);

                    reconnectTimeoutRef.current = setTimeout(() => {
                        reconnectAttempts.current++;
                        connect();
                    }, delay);
                } else if (reconnectAttempts.current >= maxReconnectAttempts) {
                    setError('Failed to reconnect to notification service');
                }
            };

            ws.onerror = (event) => {
                console.error('❌ WebSocket error:', event);
                setError('WebSocket connection error');
            };

        } catch (err) {
            console.error('❌ Failed to create WebSocket connection:', err);
            setError('Failed to create WebSocket connection');
        }
    }, [userId, getWebSocketUrl, maxNotifications]);

    // Disconnect from WebSocket
    const disconnect = useCallback(() => {
        if (reconnectTimeoutRef.current) {
            clearTimeout(reconnectTimeoutRef.current);
            reconnectTimeoutRef.current = null;
        }

        if (wsRef.current) {
            wsRef.current.close(1000, 'Manual disconnect');
            wsRef.current = null;
        }

        setIsConnected(false);
        reconnectAttempts.current = 0;
    }, []);

    // Send message to WebSocket
    const sendMessage = useCallback((message: any) => {
        if (wsRef.current?.readyState === WebSocket.OPEN) {
            const messageStr = typeof message === 'string' ? message : JSON.stringify(message);
            wsRef.current.send(messageStr);
            console.log('📤 WebSocket message sent:', messageStr);
        } else {
            console.warn('⚠️ WebSocket not connected, cannot send message');
        }
    }, []);

    // Clear all notifications
    const clearNotifications = useCallback(() => {
        setNotifications([]);
        setLastNotification(null);
    }, []);

    // Auto-connect when userId is available
    useEffect(() => {
        if (userId) {
            connect();
        } else {
            disconnect();
        }

        // Cleanup on unmount
        return () => {
            disconnect();
        };
    }, [userId, connect, disconnect]);

    // Handle page visibility changes
    useEffect(() => {
        const handleVisibilityChange = () => {
            if (document.visibilityState === 'visible' && userId && !isConnected) {
                // Reconnect when page becomes visible
                connect();
            }
        };

        document.addEventListener('visibilitychange', handleVisibilityChange);

        return () => {
            document.removeEventListener('visibilitychange', handleVisibilityChange);
        };
    }, [userId, isConnected, connect]);

    return {
        isConnected,
        lastNotification,
        notifications,
        error,
        connect,
        disconnect,
        sendMessage,
        clearNotifications
    };
};

export default useWebSocketNotifications;