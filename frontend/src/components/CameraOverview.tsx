import { Card, CardContent, CardHeader, CardTitle } from './ui/card';
import { Badge } from './ui/badge';
import { Button } from './ui/button';
import { useState, useEffect } from 'react';
import {
  Camera,
  Eye,
  Wifi,
  WifiOff,
  Play,
  Square,
  MapPin,
  Activity
} from 'lucide-react';

interface CameraData {
  id: string;
  name: string;
  location: string;
  is_online: boolean;
  assigned_usecase: string;
  detection_active: boolean;
  rtsp_url: string;
}

interface CameraOverviewProps {
  darkMode: boolean;
  onNavigateToTab?: (tab: string) => void;
  onSelectCamera?: (camera: CameraData) => void;
}

export function CameraOverview({ darkMode, onNavigateToTab, onSelectCamera }: CameraOverviewProps) {
  const [cameras, setCameras] = useState<CameraData[]>([]);
  const [loading, setLoading] = useState(true);
  const [stats, setStats] = useState({ total: 0, online: 0, offline: 0 });

  useEffect(() => {
    const fetchCameraStatus = async () => {
      try {
        const token = localStorage.getItem('csense_auth_token');
        const response = await fetch('/api/cameras/status', {
          headers: { 'Authorization': `Bearer ${token}` }
        });
        if (response.ok) {
          const data = await response.json();
          setCameras(data.cameras || []);
          setStats({
            total: data.total || 0,
            online: data.online || 0,
            offline: data.offline || 0
          });
        }
      } catch (error) {
        console.error('Failed to fetch camera status:', error);
      } finally {
        setLoading(false);
      }
    };

    fetchCameraStatus();
    const interval = setInterval(fetchCameraStatus, 10000); // Update every 10 seconds
    return () => clearInterval(interval);
  }, []);

  const handleViewLiveStream = (camera: CameraData) => {
    if (camera.rtsp_url && onSelectCamera) {
      // Convert CameraData to RealCamera format for LiveStreamViewer
      const realCamera = {
        id: camera.id,
        name: camera.name,
        streamUrl: camera.rtsp_url,
        location: camera.location,
        detectionType: camera.assigned_usecase
      };
      onSelectCamera(realCamera as any);
    }
  };

  const getUsecaseLabel = (usecase: string) => {
    const labels: { [key: string]: string } = {
      'fire-detection': 'Fire Detection',
      'fall-detection': 'Fall Detection',
      'anpr': 'License Plate',
      'worker-time-tracking': 'Worker Tracking',
      'crowd-detection': 'Crowd Detection',
      'restricted-area': 'Restricted Area',
      'none': 'No Detection'
    };
    return labels[usecase] || usecase;
  };

  if (loading) {
    return (
      <Card className={`${darkMode ? 'bg-gray-900 border-gray-800' : 'bg-white border-gray-200 shadow-sm'}`}>
        <CardContent className="p-8 text-center">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500 mx-auto mb-4"></div>
          <p className={darkMode ? 'text-gray-400' : 'text-gray-600'}>Loading camera overview...</p>
        </CardContent>
      </Card>
    );
  }

  return (
    <div className="space-y-6">
      {/* Camera Status Summary */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <Card className={`${darkMode ? 'bg-gray-900 border-gray-800' : 'bg-white border-gray-200 shadow-sm'}`}>
          <CardContent className="p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className={`text-sm ${darkMode ? 'text-gray-400' : 'text-gray-600'}`}>Total Cameras</p>
                <p className={`text-2xl ${darkMode ? 'text-white' : 'text-gray-800'}`}>{stats.total}</p>
              </div>
              <Camera className="h-8 w-8 text-blue-500" />
            </div>
          </CardContent>
        </Card>

        <Card className={`${darkMode ? 'bg-gray-900 border-gray-800' : 'bg-white border-gray-200 shadow-sm'}`}>
          <CardContent className="p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className={`text-sm ${darkMode ? 'text-gray-400' : 'text-gray-600'}`}>Online</p>
                <p className={`text-2xl ${darkMode ? 'text-white' : 'text-gray-800'}`}>{stats.online}</p>
              </div>
              <Wifi className="h-8 w-8 text-green-500" />
            </div>
          </CardContent>
        </Card>

        <Card className={`${darkMode ? 'bg-gray-900 border-gray-800' : 'bg-white border-gray-200 shadow-sm'}`}>
          <CardContent className="p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className={`text-sm ${darkMode ? 'text-gray-400' : 'text-gray-600'}`}>Offline</p>
                <p className={`text-2xl ${darkMode ? 'text-white' : 'text-gray-800'}`}>{stats.offline}</p>
              </div>
              <WifiOff className="h-8 w-8 text-red-500" />
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Camera List */}
      <Card className={`${darkMode ? 'bg-gray-900 border-gray-800' : 'bg-white border-gray-200 shadow-sm'}`}>
        <CardHeader>
          <div className="flex items-center justify-between">
            <CardTitle className={`${darkMode ? 'text-white' : 'text-gray-800'} flex items-center gap-2`}>
              <Camera className="h-5 w-5" />
              Real-time Camera Status
            </CardTitle>
            <Button
              variant="outline"
              size="sm"
              onClick={() => onNavigateToTab?.('cameras')}
              className={`${darkMode
                ? 'border-blue-600 text-blue-400 hover:bg-blue-600 hover:text-white'
                : 'border-blue-500 text-blue-600 hover:bg-blue-500 hover:text-white'}`}
            >
              <Camera className="h-4 w-4 mr-2" />
              Manage Cameras
            </Button>
          </div>
        </CardHeader>
        <CardContent>
          {cameras.length === 0 ? (
            <div className="text-center py-8">
              <Camera className={`h-12 w-12 ${darkMode ? 'text-gray-500' : 'text-gray-400'} mx-auto mb-4`} />
              <h3 className={`${darkMode ? 'text-white' : 'text-gray-800'} text-lg mb-2`}>No Cameras Found</h3>
              <p className={`${darkMode ? 'text-gray-400' : 'text-gray-500'} mb-4`}>
                Add cameras to start monitoring with C.S.E.N.S.E
              </p>
              <Button
                onClick={() => onNavigateToTab?.('cameras')}
                className="bg-blue-600 hover:bg-blue-700 text-white"
              >
                Add Camera
              </Button>
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {cameras.map((camera) => (
                <Card
                  key={camera.id}
                  className={`${darkMode
                    ? 'bg-gray-800 border-gray-700 hover:bg-gray-700/80'
                    : 'bg-gray-50 border-gray-200 hover:bg-gray-100'} 
                    transition-all duration-200 cursor-pointer`}
                  onClick={() => handleViewLiveStream(camera)}
                >
                  <CardContent className="p-4">
                    <div className="flex items-start justify-between mb-3">
                      <div className="flex-1">
                        <h4 className={`${darkMode ? 'text-white' : 'text-gray-800'} font-medium mb-1`}>
                          {camera.name}
                        </h4>
                        <div className="flex items-center gap-1 text-sm text-gray-500 mb-2">
                          <MapPin className="h-3 w-3" />
                          {camera.location || 'No location'}
                        </div>
                      </div>
                      <div className="flex items-center gap-2">
                        <Badge variant={camera.is_online ? 'default' : 'destructive'} className="text-xs">
                          {camera.is_online ? 'ONLINE' : 'OFFLINE'}
                        </Badge>
                        {camera.is_online && (
                          <Button
                            size="sm"
                            variant="outline"
                            onClick={(e) => {
                              e.stopPropagation();
                              handleViewLiveStream(camera);
                            }}
                            className="h-6 w-6 p-0"
                          >
                            <Eye className="h-3 w-3" />
                          </Button>
                        )}
                      </div>
                    </div>

                    <div className="space-y-2">
                      <div className="flex items-center justify-between text-sm">
                        <span className={`${darkMode ? 'text-gray-400' : 'text-gray-600'}`}>Detection:</span>
                        <span className={`${darkMode ? 'text-white' : 'text-gray-800'}`}>
                          {getUsecaseLabel(camera.assigned_usecase)}
                        </span>
                      </div>
                      
                      <div className="flex items-center justify-between text-sm">
                        <span className={`${darkMode ? 'text-gray-400' : 'text-gray-600'}`}>Status:</span>
                        <div className="flex items-center gap-2">
                          {camera.detection_active ? (
                            <>
                              <div className="h-2 w-2 bg-green-500 rounded-full animate-pulse" />
                              <span className="text-green-500">Active</span>
                            </>
                          ) : (
                            <>
                              <div className="h-2 w-2 bg-gray-500 rounded-full" />
                              <span className={`${darkMode ? 'text-gray-400' : 'text-gray-600'}`}>Inactive</span>
                            </>
                          )}
                        </div>
                      </div>
                    </div>

                    <div className="mt-3 pt-3 border-t border-gray-200 dark:border-gray-700">
                      <div className="flex items-center justify-between">
                        <div className="flex items-center gap-2">
                          {camera.is_online ? (
                            <Wifi className="h-4 w-4 text-green-500" />
                          ) : (
                            <WifiOff className="h-4 w-4 text-red-500" />
                          )}
                          <span className={`text-xs ${darkMode ? 'text-gray-400' : 'text-gray-600'}`}>
                            {camera.is_online ? 'Connected' : 'Disconnected'}
                          </span>
                        </div>
                        
                        <div className="flex items-center gap-1">
                          {camera.detection_active ? (
                            <Activity className="h-4 w-4 text-green-500" />
                          ) : (
                            <Square className="h-4 w-4 text-gray-500" />
                          )}
                          <span className={`text-xs ${darkMode ? 'text-gray-400' : 'text-gray-600'}`}>
                            {camera.detection_active ? 'Detecting' : 'Standby'}
                          </span>
                        </div>
                      </div>
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}