import { useState, useEffect, useRef } from 'react';
import { Card, CardContent } from './ui/card';
import { Badge } from './ui/badge';
import { Button } from './ui/button';
import { 
  AlertTriangle, 
  Camera, 
  Clock, 
  Eye, 
  X,
  Shield,
  Car,
  Flame,
  ExternalLink,
  List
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
}

interface AlertResponse {
  alerts: Alert[];
  total: number;
  stats: {
    total: number;
    fire_smoke: number;
    fall_detection: number;
    anpr: number;
  };
}

interface AlertDisplayProps {
  onViewAll?: () => void;
  isCompact?: boolean;
}


export function AlertDisplay({ onViewAll }: AlertDisplayProps) {
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [selectedAlert, setSelectedAlert] = useState<Alert | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [lastAlertCount, setLastAlertCount] = useState(0);
  
  // Audio ref for notification sound
  const audioRef = useRef<HTMLAudioElement | null>(null);

  // Initialize notification sound
  useEffect(() => {
    // Create audio element for notification sound
    audioRef.current = new Audio('data:audio/wav;base64,UklGRnoGAABXQVZFZm10IBAAAAABAAEAQB8AAEAfAAABAAgAZGF0YQoGAACBhYqFbF1fdJivrJBhNjVgodDbq2EcBj+a2/LDciUFLIHO8tiJNwgZaLvt559NEAxQp+PwtmMcBjiR1/LMeSwFJHfH8N2QQAoUXrTp66hVFApGn+LyvmMcBSeH0fPTgjEGGGu+7KOYTwwKTKXh8bNlGwc8ltryxnkpBSl2yPHWizYIF2S57aeTTgwJUajk8LxoGgU6k9n4x3UqBSJxxu/ebzkIGGS37OGQRgYWdA==');
    audioRef.current.volume = 0.3; // Set volume to 30%
  }, []);

  const playNotificationSound = () => {
    if (audioRef.current) {
      audioRef.current.currentTime = 0;
      audioRef.current.play().catch(e => {
        console.log('Could not play notification sound:', e);
      });
    }
  };

  const fetchAlerts = async () => {
    try {
      const response = await fetch('https://103.118.158.92:8005/api/alerts');
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}: ${response.statusText}`);
      }
      
      const data: AlertResponse = await response.json();
      const newAlerts = data.alerts || [];
      
      // Check if there are new alerts
      if (newAlerts.length > lastAlertCount && lastAlertCount > 0) {
        playNotificationSound();
      }
      
      setAlerts(newAlerts);
      setLastAlertCount(newAlerts.length);
      setError(null);
    } catch (err) {
      console.error('Failed to fetch alerts:', err);
      setError('Failed to load alerts');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAlerts();
    // Refresh alerts every 5 seconds
    const interval = setInterval(fetchAlerts, 5000);
    return () => clearInterval(interval);
  }, []);

  const getAlertIcon = (type: string) => {
    switch (type) {
      case 'fire-smoke':
        return <Flame className="h-4 w-4 text-red-400" />;
      case 'fall-detection':
        return <Shield className="h-4 w-4 text-blue-400" />;
      case 'anpr':
        return <Car className="h-4 w-4 text-green-400" />;
      default:
        return <AlertTriangle className="h-4 w-4 text-yellow-400" />;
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

  const formatTimestamp = (timestamp: string) => {
    try {
      const date = new Date(timestamp);
      return date.toLocaleString();
    } catch {
      return timestamp;
    }
  };

  const getImageUrl = (alert: Alert) => {
    // Try different image sources
    if (alert.image_url) {
      return alert.image_url.startsWith('http') ? alert.image_url : `https://103.118.158.92:8005${alert.image_url}`;
    }
    if (alert.metadata?.image_filename) {
      return `https://103.118.158.92:8005/snapshots/${alert.metadata.image_filename}`;
    }
    return null;
  };

  if (loading) {
    return (
      <div className="p-4 space-y-3">
        {[1, 2, 3].map((i) => (
          <div key={i} className="animate-pulse">
            <div className="h-16 bg-gray-800 rounded-lg"></div>
          </div>
        ))}
      </div>
    );
  }

  if (error) {
    return (
      <div className="p-4">
        <Card className="bg-red-950 border-red-800">
          <CardContent className="p-4">
            <div className="flex items-center gap-2 text-red-400">
              <AlertTriangle className="h-4 w-4" />
              <span className="text-sm">{error}</span>
            </div>
            <Button 
              onClick={fetchAlerts}
              size="sm"
              className="mt-2 bg-red-600 hover:bg-red-700"
            >
              Retry
            </Button>
          </CardContent>
        </Card>
      </div>
    );
  }

  return (
    <div className="space-y-3">
      {/* View All Button */}
      <div className="p-4 border-b border-gray-800">
        <Button
          onClick={onViewAll}
          className="w-full bg-blue-600 hover:bg-blue-700 flex items-center justify-center gap-2"
          size="sm"
        >
          <List className="h-4 w-4" />
          View All Alerts ({alerts.length})
        </Button>
      </div>

      {alerts.length === 0 ? (
        <div className="p-4 text-center text-gray-400">
          <Camera className="h-8 w-8 mx-auto mb-2 opacity-50" />
          <p className="text-sm">No alerts yet</p>
          <p className="text-xs text-gray-500">System is monitoring...</p>
        </div>
      ) : (
        alerts.slice().reverse().slice(0, 5).map((alert) => { // Show only latest 5 alerts
          const imageUrl = getImageUrl(alert);
          
          return (
            <Card 
              key={alert.id} 
              className={`cursor-pointer transition-all hover:scale-[1.02] border ${getAlertColor(alert.type)}`}
              onClick={() => setSelectedAlert(alert)}
            >
              <CardContent className="p-3">
                <div className="flex items-start gap-3">
                  {/* Alert Image */}
                  <div className="flex-shrink-0">
                    {imageUrl ? (
                      <img 
                        src={imageUrl}
                        alt="Alert"
                        className="w-16 h-12 object-cover rounded-lg border border-gray-600"
                        onError={(e) => {
                          const target = e.target as HTMLImageElement;
                          target.style.display = 'none';
                          target.nextElementSibling?.classList.remove('hidden');
                        }}
                      />
                    ) : null}
                    <div className={`w-16 h-12 bg-gray-800 rounded-lg border border-gray-600 flex items-center justify-center ${imageUrl ? 'hidden' : ''}`}>
                      {getAlertIcon(alert.type)}
                    </div>
                  </div>

                  {/* Alert Info */}
                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2 mb-1">
                      <Badge variant="outline" className="text-xs">
                        {alert.type.replace('-', ' ').toUpperCase()}
                      </Badge>
                      {alert.confidence > 0 && (
                        <Badge variant="secondary" className="text-xs">
                          {(alert.confidence * 100).toFixed(0)}%
                        </Badge>
                      )}
                    </div>
                    
                    <p className="text-white text-sm font-medium truncate">
                      {alert.cameraId}
                    </p>
                    
                    <p className="text-gray-400 text-xs truncate">
                      {alert.message}
                    </p>
                    
                    {/* Additional Info */}
                    {alert.metadata?.plate_number && (
                      <p className="text-green-400 text-xs font-mono">
                        Plate: {alert.metadata.plate_number}
                      </p>
                    )}
                    
                    <div className="flex items-center gap-1 mt-1 text-gray-500">
                      <Clock className="h-3 w-3" />
                      <span className="text-xs">
                        {formatTimestamp(alert.timestamp)}
                      </span>
                    </div>
                  </div>

                  {/* View Button */}
                  <Button 
                    size="sm" 
                    variant="outline"
                    className="border-gray-600 text-gray-400 hover:text-white"
                  >
                    <Eye className="h-3 w-3" />
                  </Button>
                </div>
              </CardContent>
            </Card>
          );
        })
      )}

      {alerts.length > 5 && (
        <div className="p-2 text-center">
          <Button
            variant="outline"
            size="sm"
            onClick={onViewAll}
            className="border-gray-600 text-gray-400 hover:text-white"
          >
            + {alerts.length - 5} more alerts
          </Button>
        </div>
      )}

      {/* Alert Detail Modal */}
      {selectedAlert && (
        <div className="fixed inset-0 bg-black bg-opacity-75 flex items-center justify-center p-4 z-50">
          <Card className="w-full max-w-2xl bg-gray-900 border-gray-700 max-h-[90vh] overflow-auto">
            <CardContent className="p-6">
              <div className="flex items-center justify-between mb-4">
                <h3 className="text-xl font-semibold text-white flex items-center gap-2">
                  {getAlertIcon(selectedAlert.type)}
                  Alert Details
                </h3>
                <Button 
                  variant="outline" 
                  size="sm"
                  onClick={() => setSelectedAlert(null)}
                  className="border-gray-600"
                >
                  <X className="h-4 w-4" />
                </Button>
              </div>

              {/* Alert Image */}
              {getImageUrl(selectedAlert) && (
                <div className="mb-4">
                  <img 
                    src={getImageUrl(selectedAlert)!}
                    alt="Alert Detection"
                    className="w-full rounded-lg border border-gray-600"
                  />
                </div>
              )}

              {/* Alert Information */}
              <div className="space-y-3">
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <label className="text-gray-400 text-sm">Camera ID</label>
                    <p className="text-white">{selectedAlert.cameraId}</p>
                  </div>
                  <div>
                    <label className="text-gray-400 text-sm">Detection Type</label>
                    <p className="text-white">{selectedAlert.type.replace('-', ' ')}</p>
                  </div>
                  <div>
                    <label className="text-gray-400 text-sm">Confidence</label>
                    <p className="text-white">{(selectedAlert.confidence * 100).toFixed(1)}%</p>
                  </div>
                  <div>
                    <label className="text-gray-400 text-sm">Timestamp</label>
                    <p className="text-white">{formatTimestamp(selectedAlert.timestamp)}</p>
                  </div>
                </div>

                <div>
                  <label className="text-gray-400 text-sm">Message</label>
                  <p className="text-white">{selectedAlert.message}</p>
                </div>

                {/* Metadata */}
                {selectedAlert.metadata && (
                  <div>
                    <label className="text-gray-400 text-sm">Additional Details</label>
                    <div className="bg-gray-800 p-3 rounded-lg text-xs text-gray-300 font-mono">
                      {Object.entries(selectedAlert.metadata)
                        .filter(([key, value]) => key !== 'image_base64' && value != null)
                        .map(([key, value]) => (
                          <div key={key} className="flex justify-between">
                            <span className="text-gray-400">{key}:</span>
                            <span>{String(value)}</span>
                          </div>
                        ))}
                    </div>
                  </div>
                )}

                {/* Actions */}
                <div className="flex gap-2 pt-4">
                  <Button 
                    onClick={onViewAll}
                    className="bg-blue-600 hover:bg-blue-700"
                  >
                    <List className="h-4 w-4 mr-2" />
                    View All Alerts
                  </Button>
                  <Button 
                    onClick={() => window.open('http://103.118.158.92:8001/alerts', '_blank')}
                    variant="outline"
                    className="border-gray-600"
                  >
                    <ExternalLink className="h-4 w-4 mr-2" />
                    Backend Dashboard
                  </Button>
                  <Button 
                    variant="outline"
                    onClick={() => setSelectedAlert(null)}
                    className="border-gray-600"
                  >
                    Close
                  </Button>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  );
}