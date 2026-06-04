// Firebase messaging service worker for background notifications


importScripts('https://www.gstatic.com/firebasejs/9.0.0/firebase-app-compat.js');
importScripts('https://www.gstatic.com/firebasejs/9.0.0/firebase-messaging-compat.js');

// Firebase configuration
const firebaseConfig = {
    apiKey: "AIzaSyAQ4r45QPi_-0q0lU3HtWjYZL9ns55ux0U",
    authDomain: "csense-mobile.firebaseapp.com",
    projectId: "csense-mobile",
    storageBucket: "csense-mobile.firebasestorage.app",
    messagingSenderId: "444197973349",
    appId: "1:444197973349:web:fe1f11f41856a1eda2058c",
    measurementId: "G-TG8PSL3S6W"
};

// Initialize Firebase
firebase.initializeApp(firebaseConfig);


// Retrieve Firebase Messaging object
const messaging = firebase.messaging();

// Handle background messages
messaging.onBackgroundMessage(function (payload) {
    console.log('Background FCM message received:', payload);
    
    const data = payload.data || {};
    const notification = payload.notification || {};
    
    // Extract alert information
    const title = notification.title || data.title || '🚨 C.SENSE Security Alert';
    const body = notification.body || data.message || 'New security detection';
    const cameraName = data.camera_name || 'Unknown Camera';
    const location = data.location || 'Unknown Location';
    const alertType = data.detection_type || data.type || 'detection';
    const confidence = data.confidence ? `${Math.round(data.confidence * 100)}%` : '';
    
    // Create detailed notification body
    let detailedBody = body;
    if (cameraName !== 'Unknown Camera') {
        detailedBody += `\n📹 Camera: ${cameraName}`;
    }
    if (location !== 'Unknown Location') {
        detailedBody += `\n📍 Location: ${location}`;
    }
    if (confidence) {
        detailedBody += `\n🎯 Confidence: ${confidence}`;
    }
    
    // Choose icon based on alert type
    let icon = '/favicon.ico';
    let badge = '/favicon.ico';
    
    if (alertType.includes('fire') || alertType.includes('smoke')) {
        icon = 'data:image/svg+xml,<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><text y=".9em" font-size="90">🔥</text></svg>';
    } else if (alertType.includes('fall')) {
        icon = 'data:image/svg+xml,<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><text y=".9em" font-size="90">⚠️</text></svg>';
    } else if (alertType.includes('crowd') || alertType.includes('loitering')) {
        icon = 'data:image/svg+xml,<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100"><text y=".9em" font-size="90">👥</text></svg>';
    }
    
    const notificationOptions = {
        body: detailedBody,
        icon: icon,
        badge: badge,
        requireInteraction: true, // Keep notification until user interacts
        silent: false,
        vibrate: [200, 100, 200], // Vibration pattern
        tag: data.alert_id || 'csense-alert', // Prevent duplicate notifications
        data: {
            ...data,
            url: '/alerts', // Navigate to alerts page
            alert_id: data.alert_id,
            camera_id: data.camera_id,
            timestamp: new Date().toISOString()
        },
        actions: [
            {
                action: 'view',
                title: 'View Alert',
                icon: '/favicon.ico'
            },
            {
                action: 'dismiss',
                title: 'Dismiss',
                icon: '/favicon.ico'
            }
        ]
    };
    
    // Notify any open tabs to refresh alerts
    self.clients.matchAll({ type: 'window', includeUncontrolled: true })
        .then(function(clientList) {
            clientList.forEach(function(client) {
                client.postMessage({
                    type: 'FCM_ALERT_RECEIVED',
                    alert_id: data.alert_id,
                    timestamp: new Date().toISOString()
                });
            });
        });
    
    return self.registration.showNotification(title, notificationOptions);
});

// Handle notification clicks
self.addEventListener('notificationclick', function (event) {
    console.log('Notification clicked:', event);
    
    const data = event.notification.data || {};
    const action = event.action;
    
    event.notification.close();
    
    if (action === 'dismiss') {
        // Just close the notification
        return;
    }
    
    // Default action or 'view' action
    let url = '/';
    if (action === 'view' || !action) {
        // Navigate to alerts page if we have an alert_id
        if (data.alert_id) {
            url = '/alerts';
        } else {
            url = '/dashboard';
        }
    }
    
    event.waitUntil(
        clients.matchAll({ type: 'window', includeUncontrolled: true })
            .then(function(clientList) {
                // Check if there's already a window open
                for (let i = 0; i < clientList.length; i++) {
                    const client = clientList[i];
                    if (client.url.includes(self.location.origin)) {
                        // Focus existing window and post message to navigate
                        client.postMessage({
                            type: 'FCM_NAVIGATE',
                            url: url,
                            alert_id: data.alert_id
                        });
                        return client.focus();
                    }
                }
                // Open new window if none exists
                return clients.openWindow(self.location.origin + url);
            })
    );
});

// Handle notification close
self.addEventListener('notificationclose', function (event) {
    console.log('Notification closed:', event.notification.data);
    // You can track notification dismissals here if needed
});