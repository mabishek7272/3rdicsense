import React, { useState, useEffect, useCallback, useRef } from 'react';
import { Card, CardContent } from './ui/card';
import { Badge } from './ui/badge';
import { Button } from './ui/button';
import LoadingSpinner from './ui/loading-spinner';
import { 
  RefreshCw, 
  Bell, 
  Camera, 
  Clock, 
  Wifi, 
  WifiOff,
  Eye
} from 'lucide-react';

interface Alert {
  id: string;
  camera_id: string;
  type: string;
  message: string;
  confidence: number;
  timestamp: string;
  read: boolean;
  priority: 'low' | 'medium' | 'high' | 'critical';
  has_image: boolean;
}

interface AlertSummary {
  total: number;
  unread: number;
  last_alert: Alert | null;
  updated: string;
}

export function MobileOptimizedAlerts() {
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [summary, setSummary] = useState<AlertSummary>({ total: 0, unread: 0, last_alert: null, updated: '' });
  const [loading, setLoading] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const [page, setPage] = useState(1);
  const [hasMore, setHasMore] = useState(true);
  const [isOnline, setIsOnline] = useState(navigator.onLine);
  const [selectedAlert, setSelectedAlert] = useState<Alert | null>(null);
  const [lastSync, setLastSync] = useState<string>('');
  
  const observerRef = useRef<IntersectionObserver>();
  const lastAlertRef = useCallback((node: HTMLDivElement) => {
    if (loading) return;
    if (observerRef.current) observerRef.current.disconnect();
    observerRef.current = new IntersectionObserver(entries => {
      if (entries[0].isIntersecting && hasMore) {
        loadMoreAlerts();
      }
    });
    if (node) observerRef.current.observe(node);
  }, [loading, hasMore]);

  // Network status monitoring
  useEffect(() => {
    const handleOnline = () => {
      setIsOnline(true);
      syncAlerts();
    };
    const handleOffline = () => setIsOnline(false);

    window.addEventListener('online', handleOnline);
    window.addEventListener('offline', handleOffline);

    return () => {
      window.removeEventListener('online', handleOnline);
      window.removeEventListener('offline', handleOffline);
    };
  }, []);

  // Load cached alerts on mount
  useEffect(() => {
    loadCachedAlerts();
    loadAlertSummary();
    
    // Set up periodic sync
    const interval = setInterval(() => {
      if (isOnline) syncAlerts();
    }, 30000); // Sync every 30 seconds

    return () => clearInterval(interval);
  }, []);

  const loadCachedAlerts = () => {
    try {
      const cached = localStorage.getItem('mobile_alerts_cache');
      if (cached) {
        const data = JSON.parse(cached);
        setAlerts(data.alerts || []);
        setLastSync(data.lastSync || '');
      }
    } catch (error) {
      console.error('Failed to load cached alerts:', error);
    }
  };

  const cacheAlerts = (alertsData: Alert[], syncTime: string) => {
    try {
      localStorage.setItem('mobile_alerts_cache', JSON.stringify({
        alerts: alertsData,
        lastSync: syncTime,
        cached_at: new Date().toISOString()
      }));
    } catch (error) {
      console.error('Failed to cache alerts:', error);
    }
  };

  const loadAlerts = async (pageNum: number = 1, append: boolean = false) => {
    if (!isOnline && pageNum === 1) {
      loadCachedAlerts();
      return;
    }

    try {
      setLoading(true);
      
      const token = localStorage.getItem('token');
      const response = await fetch(`/api/alerts/mobile?page=${pageNum}&limit=20`, {
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        }
      });

      if (!response.ok) throw new Error('Failed to fetch alerts');

      const data = await response.json();
      
      if (append) {
        setAlerts(prev => [...prev, ...data.alerts]);
      } else {
        setAlerts(data.alerts);
        if (pageNum === 1) {
          cacheAlerts(data.alerts, new Date().toISOString());
        }
      }
      
      setSummary(data.summary);
      setHasMore(data.alerts.length === 20);
      
    } catch (error) {
      console.error('Failed to load alerts:', error);
      if (pageNum === 1) loadCachedAlerts();
    } finally {
      setLoading(false);
    }
  };

  const loadAlertSummary = async () => {
    if (!isOnline) return;

    try {
      const token = localStorage.getItem('token');
      const response = await fetch('/api/alerts/summary', {
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        }
      });

      if (response.ok) {
        const summaryData = await response.json();
        setSummary(summaryData);
      }
    } catch (error) {
      console.error('Failed to load summary:', error);
    }
  };

  const syncAlerts = async () => {
    if (!isOnline) return;

    try {
      const token = localStorage.getItem('token');
      const response = await fetch(`/api/alerts/sync?last_sync=${lastSync}`, {
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        }
      });

      if (response.ok) {
        const data = await response.json();
        if (data.alerts.length > 0) {
          // Merge new alerts with existing ones
          setAlerts(prev => {
            const merged = [...data.alerts, ...prev];
            const unique = merged.filter((alert, index, self) => 
              index === self.findIndex(a => a.id === alert.id)
            );
            cacheAlerts(unique.slice(0, 100), data.sync_timestamp); // Keep only latest 100
            return unique;
          });
        }
        setLastSync(data.sync_timestamp);
      }
    } catch (error) {
      console.error('Sync failed:', error);
    }
  };

  const loadMoreAlerts = () => {
    if (!loading && hasMore && isOnline) {
      const nextPage = page + 1;
      setPage(nextPage);
      loadAlerts(nextPage, true);
    }
  };

  const refreshAlerts = async () => {
    setRefreshing(true);
    setPage(1);
    await loadAlerts(1, false);
    await loadAlertSummary();
    setRefreshing(false);
  };

  const markAsRead = async (alertId: string) => {
    try {
      const token = localStorage.getItem('token');
      await fetch(`/api/alerts/${alertId}/read`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        }
      });

      // Update local state
      setAlerts(prev => prev.map(alert => 
        alert.id === alertId ? { ...alert, read: true } : alert
      ));
      
      setSummary(prev => ({
        ...prev,
        unread: Math.max(0, prev.unread - 1)
      }));

    } catch (error) {
      console.error('Failed to mark as read:', error);
    }
  };

  const getAlertIcon = (type: string) => {
    switch (type) {
      case 'fire_detected':
      case 'fire-smoke':
        return '🔥';
      case 'fall_detected':
      case 'fall-detection':
        return '🚨';
      case 'anpr':
        return '🚗';
      default:
        return '⚠️';
    }
  };

  const getPriorityColor = (priority: string) => {
    switch (priority) {
      case 'critical': return 'bg-red-500';
      case 'high': return 'bg-orange-500';
      case 'medium': return 'bg-yellow-500';
      case 'low': return 'bg-green-500';
      default: return 'bg-gray-500';
    }
  };

  const formatTime = (timestamp: string) => {
    const date = new Date(timestamp);
    const now = new Date();
    const diff = now.getTime() - date.getTime();
    
    if (diff < 60000) return 'Just now';
    if (diff < 3600000) return `${Math.floor(diff / 60000)}m ago`;
    if (diff < 86400000) return `${Math.floor(diff / 3600000)}h ago`;
    return date.toLocaleDateString();
  };

  // Initial load
  useEffect(() => {
    loadAlerts();
  }, []);

  return (
    <div className="min-h-screen bg-gray-950 text-white">
      {/* Header */}
      <div className="sticky top-0 bg-gray-900 border-b border-gray-800 p-4 z-10">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <Bell className="w-6 h-6 text-blue-400" />
            <div>
              <h1 className="text-lg font-bold">Alerts</h1>
              <p className="text-sm text-gray-400">
                {summary.unread} unread of {summary.total}
              </p>
            </div>
          </div>
          
          <div className="flex items-center gap-2">
            {isOnline ? (
              <Wifi className="w-5 h-5 text-green-400" />
            ) : (
              <WifiOff className="w-5 h-5 text-red-400" />
            )}
            
            <Button
              variant="outline"
              size="sm"
              onClick={refreshAlerts}
              disabled={refreshing || !isOnline}
              className="border-gray-700"
            >
              <RefreshCw className={`w-4 h-4 ${refreshing ? 'animate-spin' : ''}`} />
            </Button>
          </div>
        </div>
      </div>

      {/* Alerts List */}
      <div className="p-4 space-y-3">
        {alerts.length === 0 ? (
          <div className="text-center py-12">
            <Bell className="w-12 h-12 text-gray-600 mx-auto mb-4" />
            <p className="text-gray-400">No alerts yet</p>
            {!isOnline && (
              <p className="text-sm text-orange-400 mt-2">
                Offline - showing cached alerts
              </p>
            )}
          </div>
        ) : (
          alerts.map((alert, index) => (
            <Card
              key={alert.id}
              ref={index === alerts.length - 1 ? lastAlertRef : null}
              className={`bg-gray-900 border-gray-700 ${!alert.read ? 'border-l-4 border-l-blue-500' : ''}`}
              onClick={() => setSelectedAlert(alert)}
            >
              <CardContent className="p-4">
                <div className="flex items-start gap-3">
                  <div className="text-2xl">{getAlertIcon(alert.type)}</div>
                  
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 mb-1">
                      <Badge className={`${getPriorityColor(alert.priority)} text-white text-xs`}>
                        {alert.priority}
                      </Badge>
                      <span className="text-xs text-gray-400 flex items-center gap-1">
                        <Camera className="w-3 h-3" />
                        {alert.camera_id}
                      </span>
                    </div>
                    
                    <p className="text-sm text-white mb-2 line-clamp-2">
                      {alert.message}
                    </p>
                    
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-2 text-xs text-gray-400">
                        <Clock className="w-3 h-3" />
                        {formatTime(alert.timestamp)}
                        {alert.confidence > 0 && (
                          <span>• {Math.round(alert.confidence * 100)}%</span>
                        )}
                      </div>
                      
                      <div className="flex items-center gap-2">
                        {alert.has_image && (
                          <Eye className="w-4 h-4 text-blue-400" />
                        )}
                        {!alert.read && (
                          <Button
                            size="sm"
                            variant="outline"
                            onClick={(e) => {
                              e.stopPropagation();
                              markAsRead(alert.id);
                            }}
                            className="text-xs border-gray-600"
                          >
                            Mark Read
                          </Button>
                        )}
                      </div>
                    </div>
                  </div>
                </div>
              </CardContent>
            </Card>
          ))
        )}
        
        {loading && (
          <div className="text-center py-4">
            <LoadingSpinner size="lg" className="mx-auto text-blue-400" />
            <p className="text-sm text-gray-400 mt-2">Loading alerts...</p>
          </div>
        )}
        
        {!hasMore && alerts.length > 0 && (
          <div className="text-center py-4">
            <p className="text-sm text-gray-400">No more alerts</p>
          </div>
        )}
      </div>

      {/* Alert Detail Modal */}
      {selectedAlert && (
        <div className="fixed inset-0 bg-black bg-opacity-75 flex items-end justify-center z-50">
          <Card className="w-full max-w-md bg-gray-900 border-gray-700 rounded-t-xl">
            <CardContent className="p-6">
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-lg font-bold">Alert Details</h3>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setSelectedAlert(null)}
                >
                  ✕
                </Button>
              </div>
              
              <div className="space-y-4">
                <div className="flex items-center gap-3">
                  <span className="text-2xl">{getAlertIcon(selectedAlert.type)}</span>
                  <div>
                    <p className="font-medium">{selectedAlert.type.replace('_', ' ').toUpperCase()}</p>
                    <p className="text-sm text-gray-400">{selectedAlert.camera_id}</p>
                  </div>
                </div>
                
                <p className="text-gray-300">{selectedAlert.message}</p>
                
                <div className="grid grid-cols-2 gap-4 text-sm">
                  <div>
                    <span className="text-gray-400">Confidence:</span>
                    <p>{Math.round(selectedAlert.confidence * 100)}%</p>
                  </div>
                  <div>
                    <span className="text-gray-400">Priority:</span>
                    <p className="capitalize">{selectedAlert.priority}</p>
                  </div>
                  <div>
                    <span className="text-gray-400">Time:</span>
                    <p>{new Date(selectedAlert.timestamp).toLocaleString()}</p>
                  </div>
                  <div>
                    <span className="text-gray-400">Status:</span>
                    <p>{selectedAlert.read ? 'Read' : 'Unread'}</p>
                  </div>
                </div>
                
                {selectedAlert.has_image && (
                  <Button 
                    className="w-full bg-blue-600 hover:bg-blue-700"
                    onClick={() => {
                      // Load full alert details with image
                      window.open(`/alerts/${selectedAlert.id}`, '_blank');
                    }}
                  >
                    <Eye className="w-4 h-4 mr-2" />
                    View Image
                  </Button>
                )}
              </div>
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  );
}

export default MobileOptimizedAlerts;