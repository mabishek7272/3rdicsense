import { useState, useEffect } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from './ui/card';
import { Badge } from './ui/badge';
import { Button } from './ui/button';
import { Wifi, WifiOff, Activity, AlertCircle } from 'lucide-react';

interface BackendStatusProps {
  onConnectionChange?: (connected: boolean) => void;
}

export function BackendStatus({ onConnectionChange }: BackendStatusProps) {
  const [detectionApiStatus, setDetectionApiStatus] = useState<'connected' | 'disconnected' | 'checking'>('checking');
  const [alertsApiStatus, setAlertsApiStatus] = useState<'connected' | 'disconnected' | 'checking'>('checking');
  const [lastCheck, setLastCheck] = useState<Date | null>(null);

  const checkBackendHealth = async () => {
    setDetectionApiStatus('checking');
    setAlertsApiStatus('checking');

    // Check Detection API (port 8001)
    try {
      const response = await fetch('https://csense.airivu.in/health', { 
        method: 'GET',
        mode: 'cors'
      });
      if (response.ok) {
        setDetectionApiStatus('connected');
      } else {
        setDetectionApiStatus('disconnected');
      }
    } catch (error) {
      console.log('Detection API not reachable:', error);
      setDetectionApiStatus('disconnected');
    }

    // Check Alerts API (port 8001)
    try {
      const response = await fetch('https://csense.airivu.in/alerts/json', {
        method: 'GET', 
        mode: 'cors'
      });
      if (response.ok) {
        setAlertsApiStatus('connected');
      } else {
        setAlertsApiStatus('disconnected');
      }
    } catch (error) {
      console.log('Alerts API not reachable:', error);
      setAlertsApiStatus('disconnected');
    }

    setLastCheck(new Date());
    
    // Notify parent component
    const bothConnected = detectionApiStatus === 'connected' && alertsApiStatus === 'connected';
    onConnectionChange?.(bothConnected);
  };

  useEffect(() => {
    // Initial check
    checkBackendHealth();
    
    // Check every 30 seconds
    const interval = setInterval(checkBackendHealth, 30000);
    
    return () => clearInterval(interval);
  }, []);

  const getStatusBadge = (status: string) => {
    switch (status) {
      case 'connected':
        return <Badge variant="default" className="bg-green-500 text-white">Connected</Badge>;
      case 'disconnected':
        return <Badge variant="destructive">Disconnected</Badge>;
      case 'checking':
        return <Badge variant="secondary">Checking...</Badge>;
      default:
        return <Badge variant="outline">Unknown</Badge>;
    }
  };

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'connected':
        return <Wifi className="h-4 w-4 text-green-500" />;
      case 'disconnected':
        return <WifiOff className="h-4 w-4 text-red-500" />;
      case 'checking':
        return <Activity className="h-4 w-4 text-blue-500 animate-pulse" />;
      default:
        return <AlertCircle className="h-4 w-4 text-gray-500" />;
    }
  };

  return (
    <Card className="bg-gray-900 border-gray-700">
      <CardHeader className="pb-3">
        <CardTitle className="text-white flex items-center gap-2 text-sm">
          <Activity className="h-4 w-4" />
          Backend Status
        </CardTitle>
      </CardHeader>
      <CardContent className="space-y-3">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            {getStatusIcon(detectionApiStatus)}
            <span className="text-sm text-gray-300">Detection API</span>
          </div>
          {getStatusBadge(detectionApiStatus)}
        </div>
        
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            {getStatusIcon(alertsApiStatus)}
            <span className="text-sm text-gray-300">Alerts API</span>
          </div>
          {getStatusBadge(alertsApiStatus)}
        </div>

        <div className="pt-2 border-t border-gray-700">
          <div className="flex items-center justify-between text-xs text-gray-500">
            <span>Last check: {lastCheck?.toLocaleTimeString() || 'Never'}</span>
            <Button 
              variant="outline" 
              size="sm" 
              onClick={checkBackendHealth}
              className="h-6 text-xs"
            >
              Refresh
            </Button>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
