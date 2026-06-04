/**
 * Real-time Notification Status Component
 * Shows connection status and notification controls in the alerts page
 */

import React, { useState } from 'react';
import { Bell, BellOff, Wifi, WifiOff, Settings, CheckCircle, AlertCircle } from 'lucide-react';
import { Button } from './ui/button';
import { Badge } from './ui/badge';
import { Card, CardContent } from './ui/card';

interface NotificationStatusProps {
    isWebSocketConnected: boolean;
    isPushSubscribed: boolean;
    connectionError?: string;
    onEnablePush: () => Promise<boolean>;
    onDisablePush: () => Promise<boolean>;
    className?: string;
}

export const NotificationStatus: React.FC<NotificationStatusProps> = ({
    isWebSocketConnected,
    isPushSubscribed,
    connectionError,
    onEnablePush,
    onDisablePush,
    className = ''
}) => {
    const [isLoading, setIsLoading] = useState(false);
    const [showDetails, setShowDetails] = useState(false);

    const handleTogglePush = async () => {
        setIsLoading(true);
        try {
            if (isPushSubscribed) {
                await onDisablePush();
            } else {
                await onEnablePush();
            }
        } catch (error) {
            console.error('Failed to toggle push notifications:', error);
        } finally {
            setIsLoading(false);
        }
    };

    const getWebSocketStatus = () => {
        if (isWebSocketConnected) {
            return (
                <div className="flex items-center space-x-2 text-green-600">
                    <Wifi className="w-4 h-4" />
                    <span className="text-sm">Real-time Connected</span>
                </div>
            );
        } else {
            return (
                <div className="flex items-center space-x-2 text-red-600">
                    <WifiOff className="w-4 h-4" />
                    <span className="text-sm">Real-time Disconnected</span>
                </div>
            );
        }
    };

    const getPushStatus = () => {
        if (isPushSubscribed) {
            return (
                <div className="flex items-center space-x-2 text-green-600">
                    <Bell className="w-4 h-4" />
                    <span className="text-sm">Push Enabled</span>
                </div>
            );
        } else {
            return (
                <div className="flex items-center space-x-2 text-gray-600">
                    <BellOff className="w-4 h-4" />
                    <span className="text-sm">Push Disabled</span>
                </div>
            );
        }
    };

    return (
        <Card className={`${className}`}>
            <CardContent className="p-4">
                <div className="flex items-center justify-between">
                    {/* Status Summary */}
                    <div className="flex items-center space-x-4">
                        <div className="flex items-center space-x-2">
                            <div className={`w-2 h-2 rounded-full ${isWebSocketConnected ? 'bg-green-500' : 'bg-red-500'
                                }`}></div>
                            <span className="text-sm font-medium">Notifications</span>
                        </div>

                        {/* Connection Badges */}
                        <div className="flex items-center space-x-2">
                            <Badge variant={isWebSocketConnected ? "default" : "secondary"} className="text-xs">
                                {isWebSocketConnected ? "Live" : "Offline"}
                            </Badge>
                            {isPushSubscribed && (
                                <Badge variant="default" className="text-xs">
                                    Push
                                </Badge>
                            )}
                        </div>
                    </div>

                    {/* Controls */}
                    <div className="flex items-center space-x-2">
                        <Button
                            variant="outline"
                            size="sm"
                            onClick={handleTogglePush}
                            disabled={isLoading}
                            className="text-xs"
                        >
                            {isLoading ? (
                                <div className="w-4 h-4 border-2 border-current border-t-transparent rounded-full animate-spin"></div>
                            ) : isPushSubscribed ? (
                                <BellOff className="w-4 h-4" />
                            ) : (
                                <Bell className="w-4 h-4" />
                            )}
                            <span className="ml-1">
                                {isPushSubscribed ? 'Disable' : 'Enable'} Push
                            </span>
                        </Button>

                        <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => setShowDetails(!showDetails)}
                            className="text-xs"
                        >
                            <Settings className="w-4 h-4" />
                        </Button>
                    </div>
                </div>

                {/* Detailed Status */}
                {showDetails && (
                    <div className="mt-4 pt-4 border-t border-gray-200 space-y-3">
                        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                            <div className="flex items-center justify-between">
                                <span className="text-sm text-gray-600">Real-time Alerts:</span>
                                {getWebSocketStatus()}
                            </div>

                            <div className="flex items-center justify-between">
                                <span className="text-sm text-gray-600">Browser Push:</span>
                                {getPushStatus()}
                            </div>
                        </div>

                        {connectionError && (
                            <div className="flex items-center space-x-2 text-red-600 bg-red-50 p-2 rounded">
                                <AlertCircle className="w-4 h-4" />
                                <span className="text-sm">{connectionError}</span>
                            </div>
                        )}

                        <div className="text-xs text-gray-500 space-y-1">
                            <p>• Real-time: Instant alerts while browsing</p>
                            <p>• Push: Notifications even when tab is closed</p>
                        </div>
                    </div>
                )}
            </CardContent>
        </Card>
    );
};

export default NotificationStatus;