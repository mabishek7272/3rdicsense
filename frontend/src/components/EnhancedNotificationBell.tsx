/**
 * Enhanced Sidebar Notification Indicator
 * Shows real-time connection status on the alerts menu item
 */

import React from 'react';
import { Bell, Wifi, WifiOff } from 'lucide-react';

interface EnhancedNotificationBellProps {
    alertCount?: number;
    isConnected?: boolean;
    className?: string;
}

export const EnhancedNotificationBell: React.FC<EnhancedNotificationBellProps> = ({
    alertCount = 0,
    isConnected = false,
    className = ''
}) => {
    return (
        <div className={`relative ${className}`}>
            <Bell className="w-5 h-5" />

            {/* Alert count badge */}
            {alertCount > 0 && (
                <span className="absolute -top-2 -right-2 bg-red-500 text-white text-xs rounded-full min-w-[16px] h-4 flex items-center justify-center px-1">
                    {alertCount > 99 ? '99+' : alertCount}
                </span>
            )}

            {/* Connection status indicator */}
            <div className={`absolute -bottom-1 -right-1 w-3 h-3 rounded-full flex items-center justify-center ${isConnected ? 'bg-green-500' : 'bg-gray-400'
                }`}>
                {isConnected ? (
                    <Wifi className="w-2 h-2 text-white" />
                ) : (
                    <WifiOff className="w-2 h-2 text-white" />
                )}
            </div>
        </div>
    );
};

export default EnhancedNotificationBell;