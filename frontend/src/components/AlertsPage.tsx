import { useState, useEffect } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from './ui/card';
import { Button } from './ui/button';
import { Badge } from './ui/badge';
import { Input } from './ui/input';
import { GoogleCalendarDatePicker } from './GoogleCalendarDatePicker';
import { MobileOptimizedAlerts } from './MobileOptimizedAlerts';
import { useAlertNotifications } from '../hooks/useAlertNotifications';
import { NotificationStatus } from './NotificationStatus';
import {
  ArrowLeft,
  Search,
  Filter,
  Download,
  Eye,
  Calendar,
  Clock,
  Shield,
  Car,
  Flame,
  AlertTriangle,
  Camera,
  RefreshCw,
  Smartphone
} from 'lucide-react';

interface Alert {
  id: string;
  cameraId: string;
  type: string;
  message: string;
  confidence: number;
  timestamp: string;
  metadata?: {
    image_base64?: string;
    image_filename?: string;
    frame_number?: number;
    detection_type?: string;
    plate_number?: string;
    angles?: any;
  };
  active: boolean;
  source: string;
  image_url?: string;
  // Enhanced properties from notifications
  isRead?: boolean;
  isRealtime?: boolean;
}

interface AlertsPageProps {
  onBack: () => void;
}

export function AlertsPage({ onBack }: AlertsPageProps) {
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [filteredAlerts, setFilteredAlerts] = useState<Alert[]>([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedType, setSelectedType] = useState<string>('all');
  const [selectedDate, setSelectedDate] = useState<Date | undefined>(undefined);
  const [selectedAlert, setSelectedAlert] = useState<Alert | null>(null);
  const [minConfidence, setMinConfidence] = useState<number>(0);
  const [isMobile, setIsMobile] = useState(window.innerWidth < 768);

  // Real-time notification integration
  const userId = 123; // TODO: Replace with actual user ID from your auth context
  const {
    isWebSocketConnected,
    isPushSubscribed,
    lastAlert,
    enablePushNotifications,
    disablePushNotifications,
    markAlertAsRead,
    enhanceAlertsWithNotifications,
    connectionStatus
  } = useAlertNotifications(userId);

  // Detect mobile/desktop
  useEffect(() => {
    const handleResize = () => setIsMobile(window.innerWidth < 768);
    window.addEventListener('resize', handleResize);
    return () => window.removeEventListener('resize', handleResize);
  }, []);

  // Real-time alert handling
  useEffect(() => {
    const handleNewAlert = (event: CustomEvent) => {
      const newAlert = event.detail;
      console.log('🚨 New real-time alert received:', newAlert);

      // Add the new alert to the beginning of the alerts list
      setAlerts(prevAlerts => [newAlert, ...prevAlerts]);

      // Show visual notification
      if (Notification.permission === 'granted') {
        new Notification(`🚨 ${newAlert.type}`, {
          body: newAlert.message,
          icon: '/favicon.ico',
          tag: `alert_${newAlert.cameraId}`,
          requireInteraction: true
        });
      }
    };

    window.addEventListener('newSecurityAlert', handleNewAlert as EventListener);

    return () => {
      window.removeEventListener('newSecurityAlert', handleNewAlert as EventListener);
    };
  }, []);

  // Use mobile component for mobile devices
  if (isMobile) {
    return <MobileOptimizedAlerts />;
  }

  const fetchAlerts = async (isRefresh = false) => {
    try {
      if (isRefresh) {
        setRefreshing(true);
      } else {
        setLoading(true);
      }

      const token = localStorage.getItem('token');
      if (!token) {
        console.error('No authentication token found');
        return;
      }

      // Use optimized mobile endpoint for better performance
      const endpoint = isMobile ? '/api/alerts/mobile' : '/api/alerts';
      const response = await fetch(endpoint, {
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        }
      });

      if (!response.ok) {
        if (response.status === 401) {
          console.error('Authentication failed - redirecting to login');
          localStorage.removeItem('token');
          window.location.href = '/login';
          return;
        }
        throw new Error(`Failed to fetch alerts: ${response.status}`);
      }

      const data = await response.json();
      console.log('Fetched alerts:', data);

      // Smart caching for desktop (mobile has its own caching)
      if (!isMobile) {
        const cachedAlerts: Alert[] = JSON.parse(localStorage.getItem('cached_alerts') || '[]');
        const newAlerts = data.alerts || [];

        const mergedAlerts = [...newAlerts];
        cachedAlerts.forEach((cached: Alert) => {
          if (!newAlerts.find((alert: Alert) => alert.id === cached.id)) {
            mergedAlerts.push(cached);
          }
        });

        localStorage.setItem('cached_alerts', JSON.stringify(newAlerts));
        setAlerts(mergedAlerts);
      } else {
        setAlerts(data.alerts || []);
      }
    } catch (error) {
      console.error('Failed to fetch alerts:', error);
      // Load from cache on error (desktop only)
      if (!isMobile) {
        const cachedAlerts: Alert[] = JSON.parse(localStorage.getItem('cached_alerts') || '[]');
        if (cachedAlerts.length > 0) {
          setAlerts(cachedAlerts);
        }
      }
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  useEffect(() => {
    // Load cached alerts immediately for better UX (desktop only)
    if (!isMobile) {
      const cachedAlerts: Alert[] = JSON.parse(localStorage.getItem('cached_alerts') || '[]');
      if (cachedAlerts.length > 0) {
        setAlerts(cachedAlerts);
        setLoading(false);
      }
    }

    fetchAlerts();
    // Longer interval for desktop, mobile handles its own sync
    const interval = setInterval(() => fetchAlerts(true), isMobile ? 30000 : 10000);
    return () => clearInterval(interval);
  }, [isMobile]);

  useEffect(() => {
    let filtered = alerts;

    // Filter by search term
    if (searchTerm) {
      const searchLower = searchTerm.toLowerCase();
      filtered = filtered.filter(alert =>
        alert.cameraId.toLowerCase().includes(searchLower) ||
        alert.message.toLowerCase().includes(searchLower) ||
        alert.type.toLowerCase().includes(searchLower) ||
        alert.source?.toLowerCase().includes(searchLower) ||
        alert.metadata?.plate_number?.toLowerCase().includes(searchLower) ||
        alert.metadata?.detection_type?.toLowerCase().includes(searchLower)
      );
    }

    // Filter by type
    if (selectedType !== 'all') {
      filtered = filtered.filter(alert => alert.type === selectedType);
    }

    // Filter by confidence
    if (minConfidence > 0) {
      filtered = filtered.filter(alert => (alert.confidence || 0) >= minConfidence / 100);
    }

    // Filter by date
    if (selectedDate) {
      const selectedDateStr = selectedDate.toISOString().split('T')[0];
      filtered = filtered.filter(alert => {
        try {
          const alertDate = new Date(alert.timestamp).toISOString().split('T')[0];
          return alertDate === selectedDateStr;
        } catch {
          // Fallback to string comparison if date parsing fails
          return alert.timestamp.startsWith(selectedDateStr);
        }
      });
    }

    console.log('Filtering alerts:', {
      totalAlerts: alerts.length,
      filteredAlerts: filtered.length,
      filters: {
        searchTerm,
        selectedType,
        minConfidence,
        selectedDate: selectedDate?.toISOString().split('T')[0]
      }
    });

    setFilteredAlerts(filtered);
  }, [alerts, searchTerm, selectedType, selectedDate, minConfidence]);

  const getAlertIcon = (type: string) => {
    switch (type) {
      case 'fire-smoke':
        return <Flame className="h-5 w-5 text-red-400" />;
      case 'fall-detection':
        return <Shield className="h-5 w-5 text-blue-400" />;
      case 'anpr':
        return <Car className="h-5 w-5 text-green-400" />;
      default:
        return <AlertTriangle className="h-5 w-5 text-yellow-400" />;
    }
  };

  const getAlertColor = (type: string) => {
    switch (type) {
      case 'fire-smoke':
        return 'border-red-500 bg-red-950';
      case 'fall-detection':
        return 'border-blue-500 bg-blue-950';
      case 'anpr':
        return 'border-green-500 bg-green-950';
      default:
        return 'border-yellow-500 bg-yellow-950';
    }
  };

  const getImageUrl = (alert: Alert) => {
    if (alert.image_url) {
      return alert.image_url.startsWith('http') ? alert.image_url : `https://csense.airivu.in${alert.image_url}`;
    }
    if (alert.metadata?.image_filename) {
      return `https://csense.airivu.in/snapshots/${alert.metadata.image_filename}`;
    }
    return null;
  };

  const formatTimestamp = (timestamp: string) => {
    try {
      const date = new Date(timestamp);
      return {
        date: date.toLocaleDateString(),
        time: date.toLocaleTimeString()
      };
    } catch {
      return { date: timestamp, time: '' };
    }
  };

  const exportAlerts = () => {
    const csv = [
      ['Timestamp', 'Camera', 'Type', 'Message', 'Confidence', 'Metadata'],
      ...filteredAlerts.map(alert => [
        alert.timestamp,
        alert.cameraId,
        alert.type,
        alert.message,
        alert.confidence,
        JSON.stringify(alert.metadata || {})
      ])
    ].map(row => row.join(',')).join('\n');

    const blob = new Blob([csv], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `alerts_${new Date().toISOString().split('T')[0]}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const alertTypes = [...new Set(alerts.map(alert => alert.type))];

  return (
    <div className="min-h-screen bg-gray-950 text-white">
      {/* Header */}
      <div className="border-b border-gray-800 p-6">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-4">
            <Button
              variant="outline"
              onClick={onBack}
              className="border-gray-700 text-gray-300 hover:bg-gray-800"
            >
              <ArrowLeft className="h-4 w-4 mr-2" />
              Back to Live View
            </Button>
            <div>
              <h1 className="text-2xl font-bold">Alert History</h1>
              <p className="text-gray-400">
                {filteredAlerts.length} of {alerts.length} alerts
                {(() => {
                  const activeFilters = [
                    searchTerm && 'Search',
                    selectedType !== 'all' && 'Type',
                    selectedDate && 'Date',
                    minConfidence > 0 && 'Confidence'
                  ].filter(Boolean);

                  return activeFilters.length > 0
                    ? ` • ${activeFilters.length} filter${activeFilters.length > 1 ? 's' : ''} active`
                    : '';
                })()}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <Button
              onClick={() => fetchAlerts(true)}
              variant="outline"
              className="border-gray-700 text-gray-300 hover:bg-gray-800"
              disabled={refreshing}
            >
              <RefreshCw className={`h-4 w-4 mr-2 ${refreshing ? 'animate-spin' : ''}`} />
              {refreshing ? 'Refreshing...' : 'Refresh'}
            </Button>
            <Button
              onClick={exportAlerts}
              className="bg-blue-600 hover:bg-blue-700"
            >
              <Download className="h-4 w-4 mr-2" />
              Export CSV
            </Button>
          </div>
        </div>
      </div>

      {/* Notification Status */}
      <NotificationStatus
        isWebSocketConnected={isWebSocketConnected}
        isPushSubscribed={isPushSubscribed}
        onEnablePush={enablePushNotifications}
        onDisablePush={disablePushNotifications}
      />

      {/* Filters */}
      <div className="p-6 border-b border-gray-800">
        <div className="grid grid-cols-1 md:grid-cols-5 gap-4">
          <div>
            <label className="text-sm text-gray-400 mb-2 block">Search</label>
            <div className="relative">
              <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-gray-400" />
              <Input
                placeholder="Search alerts..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="pl-10 bg-gray-800 border-gray-700 text-white"
              />
            </div>
          </div>

          <div>
            <label className="text-sm text-gray-400 mb-2 block">Type</label>
            <select
              value={selectedType}
              onChange={(e) => setSelectedType(e.target.value)}
              className="w-full p-2 bg-gray-800 border border-gray-700 rounded-md text-white"
            >
              <option value="all">All Types</option>
              {alertTypes.map(type => (
                <option key={type} value={type}>
                  {type.replace('-', ' ').toUpperCase()}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="text-sm text-gray-400 mb-2 block">Min Confidence</label>
            <select
              value={minConfidence}
              onChange={(e) => setMinConfidence(Number(e.target.value))}
              className="w-full p-2 bg-gray-800 border border-gray-700 rounded-md text-white"
            >
              <option value={0}>Any Confidence</option>
              <option value={50}>50%+</option>
              <option value={70}>70%+</option>
              <option value={80}>80%+</option>
              <option value={90}>90%+</option>
            </select>
          </div>

          <div>
            <label className="text-sm text-gray-400 mb-2 block">Date</label>
            <GoogleCalendarDatePicker
              selectedDate={selectedDate}
              onSelect={setSelectedDate}
              className="w-full"
            />
          </div>

          <div className="flex items-end">
            <Button
              onClick={() => {
                setSearchTerm('');
                setSelectedType('all');
                setSelectedDate(undefined);
                setMinConfidence(0);
              }}
              variant="outline"
              className="w-full border-gray-700 text-gray-300 hover:bg-gray-800"
            >
              <Filter className="h-4 w-4 mr-2" />
              Clear Filters
            </Button>
          </div>
        </div>
      </div>

      {/* Alerts Grid */}
      <div className="p-6">
        {loading ? (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
            {[1, 2, 3, 4, 5, 6, 7, 8].map((i) => (
              <div key={i} className="animate-pulse">
                <div className="h-64 bg-gray-800 rounded-lg"></div>
              </div>
            ))}
          </div>
        ) : filteredAlerts.length === 0 ? (
          <div className="text-center py-12">
            <AlertTriangle className="h-16 w-16 mx-auto text-gray-600 mb-4" />
            <h3 className="text-xl font-medium text-gray-400 mb-2">No Alerts Found</h3>
            <p className="text-gray-500">
              {alerts.length === 0
                ? "No alerts have been generated yet."
                : "Try adjusting your filters to see more results."
              }
            </p>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
            {enhanceAlertsWithNotifications(filteredAlerts).slice().reverse().map((alert: any) => {
              const imageUrl = getImageUrl(alert);
              const { date, time } = formatTimestamp(alert.timestamp);

              return (
                <Card
                  key={alert.id}
                  className={`cursor-pointer transition-all hover:scale-105 border ${getAlertColor(alert.type)}`}
                  onClick={() => {
                    setSelectedAlert(alert);
                    if (!alert.isRead) {
                      markAlertAsRead(alert.id);
                    }
                  }}
                >
                  <CardContent className="p-0">
                    {/* Alert Image */}
                    <div className="relative h-48 bg-gray-800 rounded-t-lg overflow-hidden">
                      {imageUrl ? (
                        <img
                          src={imageUrl}
                          alt="Alert Detection"
                          className="w-full h-full object-cover"
                          onError={(e) => {
                            const target = e.target as HTMLImageElement;
                            target.style.display = 'none';
                            target.nextElementSibling?.classList.remove('hidden');
                          }}
                        />
                      ) : null}
                      <div className={`absolute inset-0 flex items-center justify-center ${imageUrl ? 'hidden' : ''}`}>
                        {getAlertIcon(alert.type)}
                      </div>

                      {/* Overlay Info */}
                      <div className="absolute top-2 left-2 flex gap-2">
                        {/* Real-time LIVE indicator for new alerts */}
                        {alert.isRealtime && (
                          <Badge className="bg-red-500 animate-pulse">
                            LIVE
                          </Badge>
                        )}
                        <Badge className={alert.type === 'fire-smoke' ? 'bg-red-600' : alert.type === 'anpr' ? 'bg-green-600' : 'bg-blue-600'}>
                          {alert.type.replace('-', ' ').toUpperCase()}
                        </Badge>
                        {alert.confidence > 0 && (
                          <Badge variant="secondary">
                            {(alert.confidence * 100).toFixed(0)}%
                          </Badge>
                        )}
                      </div>

                      <div className="absolute bottom-2 right-2">
                        <Button size="sm" variant="secondary" className="opacity-80">
                          <Eye className="h-3 w-3" />
                        </Button>
                      </div>
                    </div>

                    {/* Alert Details */}
                    <div className="p-4">
                      <div className="flex items-center gap-2 mb-2">
                        <Camera className="h-4 w-4 text-gray-400" />
                        <span className="text-sm font-medium text-white truncate">
                          {alert.cameraId}
                        </span>
                        {/* Unread indicator */}
                        {!alert.isRead && (
                          <div className="w-2 h-2 bg-blue-500 rounded-full animate-pulse ml-auto" />
                        )}
                      </div>

                      <p className="text-gray-300 text-sm mb-3 line-clamp-2">
                        {alert.message}
                      </p>

                      {/* Additional Info */}
                      {alert.metadata?.plate_number && (
                        <div className="mb-2 p-2 bg-green-950 border border-green-800 rounded">
                          <p className="text-green-400 text-xs font-mono">
                            License Plate: {alert.metadata.plate_number}
                          </p>
                        </div>
                      )}

                      {alert.metadata?.angles && (
                        <div className="mb-2 p-2 bg-blue-950 border border-blue-800 rounded">
                          <p className="text-blue-400 text-xs">
                            Fall Detected: {Object.values(alert.metadata.angles)}°
                          </p>
                        </div>
                      )}

                      {/* Timestamp */}
                      <div className="flex items-center justify-between text-xs text-gray-500">
                        <div className="flex items-center gap-1">
                          <Calendar className="h-3 w-3" />
                          <span>{date}</span>
                        </div>
                        <div className="flex items-center gap-1">
                          <Clock className="h-3 w-3" />
                          <span>{time}</span>
                        </div>
                      </div>
                    </div>
                  </CardContent>
                </Card>
              );
            })}
          </div>
        )}
      </div>

      {/* Alert Detail Modal */}
      {selectedAlert && (
        <div className="fixed inset-0 bg-black bg-opacity-75 flex items-center justify-center p-4 z-50">
          <Card className="w-full max-w-4xl bg-gray-900 border-gray-700 max-h-[90vh] overflow-auto">
            <CardHeader>
              <div className="flex items-center justify-between">
                <CardTitle className="flex items-center gap-2">
                  {getAlertIcon(selectedAlert.type)}
                  Alert Details
                </CardTitle>
                <Button
                  variant="outline"
                  onClick={() => setSelectedAlert(null)}
                  className="border-gray-600"
                >
                  ✕
                </Button>
              </div>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                {/* Image */}
                <div>
                  {getImageUrl(selectedAlert) ? (
                    <img
                      src={getImageUrl(selectedAlert)!}
                      alt="Alert Detection"
                      className="w-full rounded-lg border border-gray-600"
                    />
                  ) : (
                    <div className="w-full h-64 bg-gray-800 rounded-lg flex items-center justify-center">
                      {getAlertIcon(selectedAlert.type)}
                    </div>
                  )}
                </div>

                {/* Details */}
                <div className="space-y-4">
                  <div className="grid grid-cols-2 gap-4">
                    <div>
                      <label className="text-gray-400 text-sm">Camera</label>
                      <p className="text-white">{selectedAlert.cameraId}</p>
                    </div>
                    <div>
                      <label className="text-gray-400 text-sm">Type</label>
                      <p className="text-white">{selectedAlert.type.replace('-', ' ')}</p>
                    </div>
                    <div>
                      <label className="text-gray-400 text-sm">Confidence</label>
                      <p className="text-white">{(selectedAlert.confidence * 100).toFixed(1)}%</p>
                    </div>
                    <div>
                      <label className="text-gray-400 text-sm">Timestamp</label>
                      <p className="text-white">{formatTimestamp(selectedAlert.timestamp).date} {formatTimestamp(selectedAlert.timestamp).time}</p>
                    </div>
                  </div>

                  <div>
                    <label className="text-gray-400 text-sm">Message</label>
                    <p className="text-white">{selectedAlert.message}</p>
                  </div>

                  {selectedAlert.metadata && Object.keys(selectedAlert.metadata).length > 0 && (
                    <div>
                      <label className="text-gray-400 text-sm">Metadata</label>
                      <div className="bg-gray-800 p-3 rounded-lg text-xs text-gray-300 font-mono">
                        {Object.entries(selectedAlert.metadata)
                          .filter(([key, value]) => key !== 'image_base64' && value != null)
                          .map(([key, value]) => (
                            <div key={key} className="flex justify-between py-1">
                              <span className="text-gray-400">{key}:</span>
                              <span>{String(value)}</span>
                            </div>
                          ))}
                      </div>
                    </div>
                  )}
                </div>
              </div>
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  );
}