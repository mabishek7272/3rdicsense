/**
 * React Hook for Web Push Notifications
 * Handles service worker registration and push subscription
 */

import { useState, useEffect, useCallback } from 'react';

interface WebPushSubscription {
    endpoint: string;
    keys: {
        p256dh: string;
        auth: string;
    };
}

interface UseWebPushReturn {
    isSupported: boolean;
    isSubscribed: boolean;
    subscription: WebPushSubscription | null;
    isLoading: boolean;
    error: string | null;
    subscribe: () => Promise<boolean>;
    unsubscribe: () => Promise<boolean>;
    requestPermission: () => Promise<NotificationPermission>;
}

export const useWebPush = (userId?: number): UseWebPushReturn => {
    const [isSupported, setIsSupported] = useState(false);
    const [isSubscribed, setIsSubscribed] = useState(false);
    const [subscription, setSubscription] = useState<WebPushSubscription | null>(null);
    const [isLoading, setIsLoading] = useState(false);
    const [error, setError] = useState<string | null>(null);

    // Check if web push is supported
    useEffect(() => {
        const checkSupport = () => {
            const supported =
                'serviceWorker' in navigator &&
                'PushManager' in window &&
                'Notification' in window;

            setIsSupported(supported);

            if (!supported) {
                setError('Web Push notifications are not supported in this browser');
            }
        };

        checkSupport();
    }, []);

    // Register service worker and check existing subscription
    useEffect(() => {
        if (!isSupported) return;

        const initializeServiceWorker = async () => {
            try {
                setIsLoading(true);

                // Register service worker
                const registration = await navigator.serviceWorker.register('/sw.js');
                console.log('✅ Service Worker registered:', registration);

                // Check existing subscription
                const existingSubscription = await registration.pushManager.getSubscription();

                if (existingSubscription) {
                    const subData = {
                        endpoint: existingSubscription.endpoint,
                        keys: {
                            p256dh: arrayBufferToBase64(existingSubscription.getKey('p256dh')!),
                            auth: arrayBufferToBase64(existingSubscription.getKey('auth')!)
                        }
                    };

                    setSubscription(subData);
                    setIsSubscribed(true);
                    console.log('✅ Existing subscription found:', subData);
                }
            } catch (err) {
                console.error('❌ Service Worker registration failed:', err);
                setError('Failed to register service worker');
            } finally {
                setIsLoading(false);
            }
        };

        initializeServiceWorker();
    }, [isSupported]);

    // Request notification permission
    const requestPermission = useCallback(async (): Promise<NotificationPermission> => {
        if (!isSupported) {
            throw new Error('Notifications not supported');
        }

        if (Notification.permission === 'granted') {
            return 'granted';
        }

        if (Notification.permission === 'denied') {
            throw new Error('Notifications are blocked. Please enable them in your browser settings.');
        }

        const permission = await Notification.requestPermission();
        return permission;
    }, [isSupported]);

    // Subscribe to push notifications
    const subscribe = useCallback(async (): Promise<boolean> => {
        if (!isSupported || !userId) {
            setError('Cannot subscribe: Web Push not supported or user not logged in');
            return false;
        }

        try {
            setIsLoading(true);
            setError(null);

            // Request permission first
            const permission = await requestPermission();
            if (permission !== 'granted') {
                throw new Error('Notification permission not granted');
            }

            // Get service worker registration
            const registration = await navigator.serviceWorker.ready;

            // Get VAPID public key from server
            const vapidResponse = await fetch('/api/notifications/webpush/vapid-public-key');
            if (!vapidResponse.ok) {
                throw new Error('Failed to get VAPID public key');
            }

            const { vapid_public_key } = await vapidResponse.json();

            // Subscribe to push manager
            const pushSubscription = await registration.pushManager.subscribe({
                userVisibleOnly: true,
                applicationServerKey: urlBase64ToUint8Array(vapid_public_key) as BufferSource
            });

            // Convert subscription to JSON format
            const subscriptionData = {
                endpoint: pushSubscription.endpoint,
                keys: {
                    p256dh: arrayBufferToBase64(pushSubscription.getKey('p256dh')!),
                    auth: arrayBufferToBase64(pushSubscription.getKey('auth')!)
                }
            };

            // Register subscription with server
            const response = await fetch('/api/notifications/webpush/register', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'Authorization': `Bearer ${localStorage.getItem('token')}`
                },
                body: JSON.stringify({
                    subscription: subscriptionData
                })
            });

            if (!response.ok) {
                throw new Error('Failed to register subscription with server');
            }

            setSubscription(subscriptionData);
            setIsSubscribed(true);

            console.log('✅ Push subscription successful:', subscriptionData);
            return true;

        } catch (err) {
            console.error('❌ Push subscription failed:', err);
            setError(err instanceof Error ? err.message : 'Subscription failed');
            return false;
        } finally {
            setIsLoading(false);
        }
    }, [isSupported, userId, requestPermission]);

    // Unsubscribe from push notifications
    const unsubscribe = useCallback(async (): Promise<boolean> => {
        if (!isSupported || !subscription) {
            return false;
        }

        try {
            setIsLoading(true);
            setError(null);

            const registration = await navigator.serviceWorker.ready;
            const pushSubscription = await registration.pushManager.getSubscription();

            if (pushSubscription) {
                await pushSubscription.unsubscribe();
            }

            setSubscription(null);
            setIsSubscribed(false);

            console.log('✅ Push unsubscription successful');
            return true;

        } catch (err) {
            console.error('❌ Push unsubscription failed:', err);
            setError(err instanceof Error ? err.message : 'Unsubscription failed');
            return false;
        } finally {
            setIsLoading(false);
        }
    }, [isSupported, subscription]);

    return {
        isSupported,
        isSubscribed,
        subscription,
        isLoading,
        error,
        subscribe,
        unsubscribe,
        requestPermission
    };
};

// Utility functions
function urlBase64ToUint8Array(base64String: string): Uint8Array {
    const padding = '='.repeat((4 - base64String.length % 4) % 4);
    const base64 = (base64String + padding)
        .replace(/-/g, '+')
        .replace(/_/g, '/');

    const rawData = window.atob(base64);
    const outputArray = new Uint8Array(rawData.length);

    for (let i = 0; i < rawData.length; ++i) {
        outputArray[i] = rawData.charCodeAt(i);
    }
    return outputArray;
}

function arrayBufferToBase64(buffer: ArrayBuffer): string {
    const bytes = new Uint8Array(buffer);
    let binary = '';

    for (let i = 0; i < bytes.byteLength; i++) {
        binary += String.fromCharCode(bytes[i]);
    }

    return window.btoa(binary);
}

export default useWebPush;