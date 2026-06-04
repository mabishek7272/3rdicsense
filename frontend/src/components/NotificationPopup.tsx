import React, { useState, useEffect } from 'react';
import { X, Bell, Volume2 } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { playNotificationSound } from '../utils/soundUtils';

interface NotificationPopupProps {
  id: string;
  type: 'error' | 'warning' | 'info' | 'success';
  title: string;
  message: string;
  timestamp: string;
  image_url?: string;  // Changed from image_base64 to image_url
  onClose: (id: string) => void;
  onNavigateToAlerts: () => void;
  playSound?: boolean;
}

export function NotificationPopup({ 
  id, 
  type, 
  title, 
  message, 
  timestamp, 
  image_url,  // Updated parameter name
  onClose, 
  onNavigateToAlerts,
  playSound = true 
}: NotificationPopupProps) {
  const [isVisible, setIsVisible] = useState(true);
  const navigate = useNavigate();

  // Play notification sound when popup appears
  useEffect(() => {
    if (playSound && isVisible) {
      console.log('🔊 Attempting to play notification sound');
      
      // Try to play MP3 file first
      const audio = new Audio('/assets/error-011-352286.mp3');
      audio.volume = 0.7;
      
      const playPromise = audio.play();
      
      if (playPromise !== undefined) {
        playPromise
          .then(() => {
            console.log('✅ MP3 notification sound played successfully');
          })
          .catch(async (error) => {
            console.warn('❌ Could not play MP3 sound, trying Web Audio API fallback:', error);
            
            // Fallback: Use Web Audio API
            try {
              await playNotificationSound(type);
              console.log('✅ Web Audio API fallback sound played');
            } catch (webAudioError) {
              console.warn('❌ All sound methods failed:', webAudioError);
            }
          });
      }
    } else {
      console.log('🔇 Sound not played:', { playSound, isVisible });
    }
  }, [playSound, isVisible, type]);

  // Auto-dismiss after 10 seconds for non-critical alerts
  useEffect(() => {
    if (type !== 'error') {
      const timer = setTimeout(() => {
        handleClose();
      }, 10000);
      return () => clearTimeout(timer);
    }
  }, [type]);

  const handleClose = () => {
    setIsVisible(false);
    setTimeout(() => {
      onClose(id);
    }, 300); // Allow exit animation to complete
  };

  const handleClick = () => {
    // Enable audio context for future notifications on user interaction
    if (playSound) {
      console.log('🔊 User clicked notification - audio context enabled');
    }
    onNavigateToAlerts();
    handleClose();
  };

  const getIconColor = () => {
    switch (type) {
      case 'error': return 'text-red-500';
      case 'warning': return 'text-yellow-500';
      case 'success': return 'text-green-500';
      default: return 'text-blue-500';
    }
  };

  const getBorderColor = () => {
    switch (type) {
      case 'error': return 'border-red-500';
      case 'warning': return 'border-yellow-500';
      case 'success': return 'border-green-500';
      default: return 'border-blue-500';
    }
  };

  const getBackgroundColor = () => {
    switch (type) {
      case 'error': return 'bg-red-50 dark:bg-red-900/20';
      case 'warning': return 'bg-yellow-50 dark:bg-yellow-900/20';
      case 'success': return 'bg-green-50 dark:bg-green-900/20';
      default: return 'bg-blue-50 dark:bg-blue-900/20';
    }
  };

  const formatTime = (timestamp: string) => {
    try {
      const date = new Date(timestamp);
      return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    } catch {
      return 'Now';
    }
  };

  if (!isVisible) return null;

  return (
    <div className={`w-96 max-w-sm transform transition-all duration-300 ease-out ${
      isVisible ? 'translate-x-0 opacity-100' : 'translate-x-full opacity-0'
    }`}>
      <div 
        className={`
          ${getBackgroundColor()} 
          ${getBorderColor()} 
          border-l-4 rounded-lg shadow-lg backdrop-blur-sm 
          cursor-pointer hover:shadow-xl transition-shadow duration-200
          dark:border-opacity-70
        `}
        onClick={handleClick}
      >
        {/* Header */}
        <div className="flex items-start justify-between p-4 pb-2">
          <div className="flex items-center gap-2">
            <div className={`${getIconColor()} animate-pulse`}>
              {type === 'error' ? <Bell size={20} /> : <Volume2 size={20} />}
            </div>
            <h3 className="font-semibold text-gray-900 dark:text-white text-sm">
              {title}
            </h3>
            <span className="text-xs text-gray-500 dark:text-gray-400">
              {formatTime(timestamp)}
            </span>
          </div>
          <button
            onClick={(e) => {
              e.stopPropagation();
              handleClose();
            }}
            className="text-gray-400 hover:text-gray-600 dark:hover:text-gray-300 transition-colors"
          >
            <X size={18} />
          </button>
        </div>

        {/* Content */}
        <div className="px-4 pb-4">
          <p className="text-gray-700 dark:text-gray-300 text-sm mb-3">
            {message}
          </p>

          {/* Image preview if available */}
          {image_url && (
            <div className="mb-3">
              <img 
                src={image_url?.startsWith('http') ? image_url : `${import.meta.env.VITE_API_BASE_URL || 'https://csense.airivu.in'}${image_url}`}
                alt="Alert snapshot"
                className="w-full h-24 object-cover rounded border"
                loading="lazy"
                onError={(e) => {
                  // Hide image if it fails to load
                  console.warn('Failed to load alert image:', image_url);
                  e.currentTarget.style.display = 'none';
                }}
              />
            </div>
          )}

          {/* Action hint */}
          <div className="flex items-center justify-between">
            <span className="text-xs text-gray-500 dark:text-gray-400">
              Click to view in alerts page
            </span>
            <div className="flex items-center gap-1">
              <div className={`w-2 h-2 rounded-full ${
                type === 'error' ? 'bg-red-500' : 
                type === 'warning' ? 'bg-yellow-500' : 
                type === 'success' ? 'bg-green-500' : 'bg-blue-500'
              } animate-pulse`}></div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

// Notification Container Component
interface NotificationContainerProps {
  notifications: NotificationPopupProps[];
  onDismiss: (id: string) => void;
  onNavigateToAlerts: () => void;
}

export function NotificationContainer({ 
  notifications, 
  onDismiss, 
  onNavigateToAlerts 
}: NotificationContainerProps) {
  return (
    <div className="fixed inset-0 pointer-events-none z-40">
      <div className="flex flex-col items-end gap-2 p-4">
        {notifications.map((notification, index) => (
          <div key={notification.id} className="pointer-events-auto" style={{ zIndex: 50 + index }}>
            <NotificationPopup
              {...notification}
              onClose={onDismiss}
              onNavigateToAlerts={onNavigateToAlerts}
            />
          </div>
        ))}
      </div>
    </div>
  );
}