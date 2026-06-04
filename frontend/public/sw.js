// Service Worker for Web Push Notifications
// Place this file in the public folder of your React app

console.log('🚀 C.SENSE Service Worker loaded');

// Install event
self.addEventListener('install', (event) => {
    console.log('✅ Service Worker installing');
    self.skipWaiting();
});

// Activate event
self.addEventListener('activate', (event) => {
    console.log('✅ Service Worker activating');
    event.waitUntil(self.clients.claim());
});

// Push event - handle incoming notifications
self.addEventListener('push', (event) => {
    console.log('📬 Push event received:', event);

    let notificationData = {};

    try {
        if (event.data) {
            notificationData = event.data.json();
            console.log('📬 Push notification data:', notificationData);
        }
    } catch (error) {
        console.error('❌ Error parsing push data:', error);
        notificationData = {
            title: 'C.SENSE Alert',
            body: 'New security notification received',
            icon: '/favicon.ico'
        };
    }

    const options = {
        body: notificationData.body || 'New notification',
        icon: notificationData.icon || '/favicon.ico',
        badge: notificationData.badge || '/favicon.ico',
        data: notificationData.data || {},
        actions: notificationData.actions || [
            {
                action: 'view',
                title: 'View Alert',
                icon: '/favicon.ico'
            },
            {
                action: 'dismiss',
                title: 'Dismiss'
            }
        ],
        requireInteraction: notificationData.data?.type === 'security_alert',
        tag: notificationData.data?.camera_id || 'csense-notification',
        renotify: true,
        vibrate: notificationData.data?.type === 'security_alert' ? [200, 100, 200] : [100]
    };

    event.waitUntil(
        self.registration.showNotification(
            notificationData.title || 'C.SENSE Security Alert',
            options
        )
    );
});

// Notification click event
self.addEventListener('notificationclick', (event) => {
    console.log('🔔 Notification clicked:', event.notification);

    const action = event.action;
    const data = event.notification.data;

    event.notification.close();

    if (action === 'dismiss') {
        return;
    }

    // Default action or 'view' action
    event.waitUntil(
        clients.matchAll({ type: 'window', includeUncontrolled: true })
            .then((clientList) => {
                // Try to focus existing window
                for (const client of clientList) {
                    if (client.url.includes('csense') && 'focus' in client) {
                        return client.focus();
                    }
                }

                // Open new window if no existing window found
                let url = '/';

                // Navigate to specific page based on notification type
                if (data?.type === 'security_alert' && data?.camera_id) {
                    url = `/alerts/${data.camera_id}`;
                } else if (data?.url) {
                    url = data.url;
                }

                if (clients.openWindow) {
                    return clients.openWindow(url);
                }
            })
    );
});

// Background sync (for offline functionality)
self.addEventListener('sync', (event) => {
    console.log('🔄 Background sync:', event.tag);

    if (event.tag === 'notification-sync') {
        event.waitUntil(
            // Handle offline notification sync if needed
            syncNotifications()
        );
    }
});

// Message event (for communication with main thread)
self.addEventListener('message', (event) => {
    console.log('💬 Service Worker message received:', event.data);

    if (event.data && event.data.type === 'SKIP_WAITING') {
        self.skipWaiting();
    }
});

// Helper function for syncing notifications (placeholder)
async function syncNotifications() {
    console.log('🔄 Syncing notifications...');
    // Implement offline notification sync logic here if needed
    return Promise.resolve();
}