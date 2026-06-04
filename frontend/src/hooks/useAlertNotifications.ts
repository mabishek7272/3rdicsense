/**
 * Enhanced Alert Notifications Hook
 * Integrates real-time notifications with existing alerts system
 */

import { useState, useEffect, useCallback } from 'react';
import { useWebSocketNotifications } from './useWebSocketNotifications';
import { useWebPush } from './useWebPush';

interface AlertNotification {
    id: string;
    cameraId: string;
    type: string;
    message: string;
    confidence: number;
    timestamp: string;
    metadata?: any;
    active: boolean;
    source: string;
    image_url?: string;
}

interface UseAlertNotificationsReturn {
    // Real-time notification state
    isWebSocketConnected: boolean;
    isPushSubscribed: boolean;
    lastAlert: AlertNotification | null;

    // Notification management
    enablePushNotifications: () => Promise<boolean>;
    disablePushNotifications: () => Promise<boolean>;
    markAlertAsRead: (alertId: string) => void;

    // Alert enhancement
    enhanceAlertsWithNotifications: (alerts: any[]) => AlertNotification[];

    // Connection status
    connectionStatus: {
        websocket: boolean;
        webPush: boolean;
        error?: string;
    };
}

export const useAlertNotifications = (userId: number | null): UseAlertNotificationsReturn => {
    const [lastAlert, setLastAlert] = useState<AlertNotification | null>(null);
    const [readAlerts, setReadAlerts] = useState<Set<string>>(new Set());

    // WebSocket notifications for real-time alerts
    const {
        isConnected: isWebSocketConnected,
        lastNotification,
        error: wsError
    } = useWebSocketNotifications(userId);

    // Web Push notifications for browser notifications
    const {
        isSupported: pushSupported,
        isSubscribed: isPushSubscribed,
        subscribe: subscribePush,
        unsubscribe: unsubscribePush,
        error: pushError
    } = useWebPush(userId || undefined);

    // Handle incoming WebSocket notifications and convert to alerts
    useEffect(() => {
        if (lastNotification && lastNotification.type === 'security_alert') {
            const alertData: AlertNotification = {
                id: `ws_${Date.now()}`,
                cameraId: lastNotification.data?.camera_id || 'unknown',
                type: lastNotification.data?.detection_type || 'Security Alert',
                message: lastNotification.body || 'New security detection',
                confidence: parseFloat(lastNotification.data?.confidence || '0'),
                timestamp: lastNotification.timestamp || new Date().toISOString(),
                metadata: lastNotification.data,
                active: true,
                source: 'websocket',
                image_url: lastNotification.data?.image_url
            };

            setLastAlert(alertData);

            // Show browser notification if supported
            if (Notification.permission === 'granted') {
                new Notification(`🚨 ${alertData.type}`, {
                    body: alertData.message,
                    icon: '/favicon.ico',
                    tag: `alert_${alertData.cameraId}`,
                    requireInteraction: true
                });
            }

            // Trigger custom event for alerts page to refresh
            window.dispatchEvent(new CustomEvent('newSecurityAlert', {
                detail: alertData
            }));
        }
    }, [lastNotification]);

    const enablePushNotifications = useCallback(async (): Promise<boolean> => {
        if (!pushSupported) {
            console.warn('Push notifications not supported');
            return false;
        }
        return await subscribePush();
    }, [pushSupported, subscribePush]);

    const disablePushNotifications = useCallback(async (): Promise<boolean> => {
        return await unsubscribePush();
    }, [unsubscribePush]);

    const markAlertAsRead = useCallback((alertId: string) => {
        setReadAlerts(prev => new Set([...prev, alertId]));
    }, []);

    const enhanceAlertsWithNotifications = useCallback((alerts: any[]): AlertNotification[] => {
        return alerts.map(alert => ({
            ...alert,
            isRead: readAlerts.has(alert.id),
            isRealtime: alert.source === 'websocket'
        }));
    }, [readAlerts]);

    const connectionStatus = {
        websocket: isWebSocketConnected,
        webPush: isPushSubscribed,
        error: wsError || pushError || undefined
    };

    return {
        isWebSocketConnected,
        isPushSubscribed,
        lastAlert,
        enablePushNotifications,
        disablePushNotifications,
        markAlertAsRead,
        enhanceAlertsWithNotifications,
        connectionStatus
    };
};

export default useAlertNotifications;