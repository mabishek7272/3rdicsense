import React, { createContext, useContext, useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';

interface NotificationContextType {
  notifications: PopupNotification[];
  removeNotification: (id: string) => void;
}

interface PopupNotification {
  id: string;
  title: string;
  message: string;
  type: 'success' | 'error' | 'warning' | 'info';
  timestamp: Date;
}

const NotificationContext = createContext<NotificationContextType | null>(null);

export const useNotifications = () => {
  const context = useContext(NotificationContext);
  if (!context) {
    throw new Error('useNotifications must be used within NotificationProvider');
  }
  return context;
};

export const GlobalNotificationProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [notifications, setNotifications] = useState<PopupNotification[]>([]);
  const [hasNotificationPermission, setHasNotificationPermission] = useState(false);
  const [userHasInteracted, setUserHasInteracted] = useState(false);
  const navigate = useNavigate();

  // Request notification permission and set up user interaction detection
  useEffect(() => {
    if ('Notification' in window) {
      Notification.requestPermission().then(permission => {
        setHasNotificationPermission(permission === 'granted');
      });
    }
    
    // Enable audio after first user interaction
    const enableAudio = () => {
      setUserHasInteracted(true);
      document.removeEventListener('click', enableAudio);
      document.removeEventListener('keydown', enableAudio);
    };
    
    document.addEventListener('click', enableAudio);
    document.addEventListener('keydown', enableAudio);
    
    return () => {
      document.removeEventListener('click', enableAudio);
      document.removeEventListener('keydown', enableAudio);
    };
  }, []);

  // FCM handles all notifications now - WebSocket alert system removed to prevent duplicates
  // Only FCM notifications will be shown, no frontend WebSocket alerts
  console.log('🔥 WebSocket alert system DISABLED - FCM only mode active');

  const removeNotification = (id: string) => {
    setNotifications(prev => prev.filter(n => n.id !== id));
  };

  return (
    <NotificationContext.Provider value={{ notifications, removeNotification }}>
      {children}
      
      {/* Global Popup Notifications */}
      <div className="fixed top-4 right-4 z-[9999] space-y-3 pointer-events-none">
        <div className="pointer-events-auto space-y-3">
        {notifications.map((notification) => {
          const getIcon = () => {
            if (notification.type === 'error') return '🔥';
            if (notification.type === 'warning') return '⚠️';
            if (notification.type === 'success') return '✅';
            return '🔔';
          };
          
          const getBgColor = () => {
            if (notification.type === 'error') return 'bg-red-100 border-red-500 shadow-red-200';
            if (notification.type === 'warning') return 'bg-orange-100 border-orange-500 shadow-orange-200';
            if (notification.type === 'success') return 'bg-green-100 border-green-500 shadow-green-200';
            return 'bg-blue-100 border-blue-500 shadow-blue-200';
          };
          
          return (
            <div
              key={notification.id}
              className={`max-w-sm w-full ${getBgColor()} rounded-lg shadow-xl border-l-4 p-4 cursor-pointer hover:shadow-2xl transition-all`}
              style={{ 
                animation: 'slideInRight 0.3s ease-out',
                zIndex: 10000,
                pointerEvents: 'auto'
              }}
              onClick={() => {
                console.log('🌐 GLOBAL: Popup clicked, navigating to alerts');
                navigate('/alerts');
                removeNotification(notification.id);
              }}
            >
              <div className="flex items-start">
                <div className="flex-shrink-0 text-2xl mr-3">
                  {getIcon()}
                </div>
                <div className="flex-1">
                  <p className="text-sm font-bold text-gray-900">
                    {notification.title}
                  </p>
                  <p className="mt-1 text-sm text-gray-800">
                    {notification.message}
                  </p>
                  <p className="mt-1 text-xs text-gray-600">
                    {notification.timestamp.toLocaleTimeString()}
                  </p>
                  <p className="mt-1 text-xs text-blue-600 font-medium">
                    Click to view alerts
                  </p>
                </div>
                <div className="ml-4 flex-shrink-0">
                  <button
                    className="bg-white rounded-full p-1 text-gray-400 hover:text-gray-600 shadow-sm"
                    onClick={(e) => {
                      e.stopPropagation();
                      removeNotification(notification.id);
                    }}
                  >
                    ✕
                  </button>
                </div>
              </div>
            </div>
          );
        })}
        </div>
      </div>
      
      <style>{`
        @keyframes slideInRight {
          from {
            transform: translateX(100%);
            opacity: 0;
          }
          to {
            transform: translateX(0);
            opacity: 1;
          }
        }
      `}</style>
    </NotificationContext.Provider>
  );
};