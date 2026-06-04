import { useState, useEffect } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from './ui/card';
import { Button } from './ui/button';
import { Alert } from './ui/alert';
import { apiService, authAPI } from '../services/api';
import { Camera as CameraType } from '../types/camera';
import { 
  Camera as CameraIcon, 
  RefreshCw, 
  AlertTriangle, 
  Wifi, 
  WifiOff,
  Maximize,
  Loader2,
  Image as ImageIcon,
  Clock
} from 'lucide-react';

interface LiveSnapProps {
  setupData: any;
  onAddAlert: (alert: any) => void;
  startDetection?: (cameraIp: string, cameraId: string) => Promise<any>;
  stopDetection?: () => Promise<any>;
  detectionActive?: boolean;
  onNavigateToTab?: (tab: string) => void;
}

// Camera Detection Button Component
const CameraDetectionButton = ({ camera }: { camera: CameraType }) => {
  const [isDetectionActive, setIsDetectionActive] = useState(false);
  const [isLoading, setIsLoading] = useState(false);

  const handleStartDetection = async () => {
    setIsLoading(true);
    try {
      console.log('🔄 Starting detection for camera:', camera);
      
      const response = await apiService.startDetection(
        camera.streamUrl,
        camera.id,
        camera.detectionType as any
      );
      
      console.log('✅ Detection started successfully:', response);
      setIsDetectionActive(true);
      
    } catch (error) {
      console.error('❌ Failed to start detection:', error);
      alert(`Failed to start detection: ${error instanceof Error ? error.message : 'Unknown error'}`);
    } finally {
      setIsLoading(false);
    }
  };

  const handleStopDetection = async () => {
    setIsLoading(true);
    try {
      console.log('⏹️ Stopping detection for camera:', camera.id);
      
      const response = await apiService.stopDetection(camera.id);
      
      console.log('✅ Detection stopped successfully:', response);
      setIsDetectionActive(false);
      
    } catch (error) {
      console.error('❌ Failed to stop detection:', error);
      alert(`Failed to stop detection: ${error instanceof Error ? error.message : 'Unknown error'}`);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="flex gap-2">
      {!isDetectionActive ? (
        <Button
          onClick={handleStartDetection}
          disabled={isLoading}
          className="bg-green-600 hover:bg-green-700 text-white"
          size="sm"
        >
          {isLoading ? (
            <>
              <Loader2 className="h-4 w-4 mr-2 animate-spin" />
              Starting...
            </>
          ) : (
            <>Start Detection</>
          )}
        </Button>
      ) : (
        <Button
          onClick={handleStopDetection}
          disabled={isLoading}
          className="bg-red-600 hover:bg-red-700 text-white"
          size="sm"
        >
          {isLoading ? (
            <>
              <Loader2 className="h-4 w-4 mr-2 animate-spin" />
              Stopping...
            </>
          ) : (
            <>Stop</>
          )}
        </Button>
      )}
      
      {isDetectionActive && (
        <div className="flex items-center gap-1 text-green-600 text-sm">
          <div className="h-2 w-2 bg-green-500 rounded-full animate-pulse"></div>
          Processing...
        </div>
      )}
    </div>
  );
};

interface CameraSnapshotProps {
  camera: CameraType;
}

const CameraSnapshot = ({ camera }: CameraSnapshotProps) => {
  const [snapshot, setSnapshot] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [lastUpdate, setLastUpdate] = useState<Date | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Auto-refresh snapshot every 5 minutes
  useEffect(() => {
    fetchSnapshot();
    const interval = setInterval(fetchSnapshot, 5 * 60 * 1000); // 5 minutes
    return () => clearInterval(interval);
  }, [camera.id]);

  const fetchSnapshot = async () => {
    setIsLoading(true);
    setError(null);
    
    try {
      const blob = await authAPI.getCameraSnapshot(camera.id, camera.streamUrl);
      const imageUrl = URL.createObjectURL(blob);
      setSnapshot(imageUrl);
      setLastUpdate(new Date());
    } catch (err) {
      console.error('Error fetching snapshot:', err);
      setError('Network error');
    } finally {
      setIsLoading(false);
    }
  };

  const handleManualRefresh = () => {
    fetchSnapshot();
  };

  return (
    <Card className="bg-gray-900 border-gray-800">
      <CardHeader className="pb-3">
        <div className="flex items-center justify-between">
          <CardTitle className="text-white text-sm md:text-base flex items-center gap-2">
            <CameraIcon className="h-4 w-4" />
            {camera.name}
          </CardTitle>
          <div className="flex items-center gap-2">
            <div className={`h-2 w-2 rounded-full ${camera.status === 'online' ? 'bg-green-500' : 'bg-red-500'}`}></div>
            <span className="text-xs text-gray-400 uppercase">
              RTSP
            </span>
          </div>
        </div>
        <p className="text-xs md:text-sm text-gray-400">
          {camera.location || 'Camera location'} • {camera.detectionType}
        </p>
      </CardHeader>
      
      <CardContent className="pt-0">
        {/* Snapshot Display */}
        <div className="aspect-video bg-gray-800 rounded-lg mb-3 relative overflow-hidden">
          {isLoading ? (
            <div className="absolute inset-0 flex items-center justify-center">
              <Loader2 className="h-8 w-8 text-blue-500 animate-spin" />
              <span className="ml-2 text-white">Capturing...</span>
            </div>
          ) : snapshot ? (
            <img 
              src={snapshot} 
              alt={`${camera.name} snapshot`}
              className="w-full h-full object-cover"
            />
          ) : error ? (
            <div className="absolute inset-0 flex items-center justify-center">
              <div className="text-center">
                <AlertTriangle className="h-8 w-8 text-red-500 mx-auto mb-2" />
                <p className="text-red-400 text-sm">{error}</p>
              </div>
            </div>
          ) : (
            <div className="absolute inset-0 flex items-center justify-center">
              <div className="text-center">
                <ImageIcon className="h-8 w-8 text-gray-600 mx-auto mb-2" />
                <p className="text-gray-400 text-sm">No snapshot available</p>
              </div>
            </div>
          )}

          {/* Status overlay */}
          <div className="absolute top-2 left-2 flex items-center gap-2 bg-black/70 rounded px-2 py-1">
            {camera.status === 'online' ? (
              <Wifi className="h-3 w-3 text-green-400" />
            ) : (
              <WifiOff className="h-3 w-3 text-red-400" />
            )}
            <span className="text-white text-xs">
              {camera.status === 'online' ? 'ONLINE' : 'OFFLINE'}
            </span>
          </div>

          {/* Camera info overlay */}
          <div className="absolute top-2 right-2 bg-black/70 rounded px-2 py-1">
            <span className="text-white text-xs">{camera.ip}</span>
          </div>

          {/* Last update info */}
          {lastUpdate && (
            <div className="absolute bottom-2 left-2 bg-black/70 rounded px-2 py-1">
              <div className="flex items-center gap-1">
                <Clock className="h-3 w-3 text-blue-400" />
                <span className="text-white text-xs">
                  {lastUpdate.toLocaleTimeString()}
                </span>
              </div>
            </div>
          )}
        </div>

        {/* Stream Info */}
        <div className="text-xs text-gray-400 mb-3 space-y-1">
          <div>Stream: {camera.streamUrl.replace(/\/\/.*:.*@/, '//***:***@')}</div>
          <div>Detection: {camera.detectionType}</div>
          <div>Status: 
            <span className={`ml-1 ${camera.status === 'online' ? 'text-green-400' : 'text-red-400'}`}>
              {camera.status === 'online' ? '🟢 online' : '🔴 offline'}
            </span>
          </div>
        </div>

        {/* Control Buttons */}
        <div className="flex items-center justify-between">
          <div className="flex gap-2">
            <Button
              onClick={handleManualRefresh}
              disabled={isLoading}
              variant="outline"
              size="sm"
              className="border-gray-700 text-gray-300 hover:bg-gray-800"
            >
              <RefreshCw className={`h-4 w-4 mr-1 ${isLoading ? 'animate-spin' : ''}`} />
              Live Snap
            </Button>
            
            <Button
              variant="outline"
              size="sm"
              className="border-gray-700 text-gray-300 hover:bg-gray-800"
            >
              <Maximize className="h-4 w-4 mr-1" />
              View
            </Button>
          </div>

          {/* Detection Controls */}
          <CameraDetectionButton camera={camera} />
        </div>
      </CardContent>
    </Card>
  );
};

export function LiveSnap({ setupData, onAddAlert, startDetection, stopDetection, detectionActive, onNavigateToTab }: LiveSnapProps) {
  // Use props in component
  useEffect(() => {
    if (detectionActive !== undefined) {
      setGlobalDetectionActive(detectionActive);
    }
  }, [detectionActive]);

  const handleAddAlert = (alert: any) => {
    onAddAlert?.(alert);
  };

  const handleDetectionStart = async (cameraIp: string, cameraId: string) => {
    if (startDetection) {
      await startDetection(cameraIp, cameraId);
    }
  };

  const handleDetectionStop = async () => {
    if (stopDetection) {
      await stopDetection();
    }
  };

  const [cameras, setCameras] = useState<CameraType[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [globalDetectionActive, setGlobalDetectionActive] = useState(false);

  useEffect(() => {
    loadCameras();
  }, []);

  const loadCameras = () => {
    try {
      const savedCameras = localStorage.getItem('csense-cameras');
      if (savedCameras) {
        const parsedCameras = JSON.parse(savedCameras);
        setCameras(parsedCameras);
        console.log('📷 Loaded cameras:', parsedCameras);
      } else {
        console.log('📷 No cameras found in localStorage');
      }
    } catch (err) {
      console.error('❌ Error loading cameras:', err);
      setError('Failed to load camera configuration');
    } finally {
      setIsLoading(false);
    }
  };

  const startDetectionForAll = async () => {
    setGlobalDetectionActive(true);
    
    for (const camera of cameras) {
      try {
        if (setupData?.isDemoMode) {
          await handleDetectionStart(camera.streamUrl, camera.id);
        } else {
          await apiService.startDetection(
            camera.streamUrl,
            camera.id,
            camera.detectionType as any
          );
        }
        console.log(`✅ Started detection for ${camera.name}`);
        handleAddAlert({
          type: 'info',
          message: `Started detection for ${camera.name}`,
          priority: 'low'
        });
      } catch (error) {
        console.error(`❌ Failed to start detection for ${camera.name}:`, error);
      }
    }
  };

  const stopDetectionForAll = async () => {
    setGlobalDetectionActive(false);
    
    for (const camera of cameras) {
      try {
        if (setupData?.isDemoMode) {
          await handleDetectionStop();
        } else {
          await apiService.stopDetection(camera.id);
        }
        console.log(`⏹️ Stopped detection for ${camera.name}`);
        handleAddAlert({
          type: 'info',
          message: `Stopped detection for ${camera.name}`,
          priority: 'low'
        });
      } catch (error) {
        console.error(`❌ Failed to stop detection for ${camera.name}:`, error);
      }
    }
  };

  if (isLoading) {
    return (
      <div className="p-4 md:p-6 space-y-4 md:space-y-6 bg-gray-950">
        <div className="flex items-center justify-center py-12">
          <Loader2 className="h-8 w-8 animate-spin text-blue-500" />
          <span className="ml-2 text-white">Loading cameras...</span>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="p-4 md:p-6 space-y-4 md:space-y-6 bg-gray-950">
        <Alert className="border-red-500/50 bg-red-500/10">
          <AlertTriangle className="h-4 w-4 text-red-400" />
          <div className="text-red-400">
            <strong>Error:</strong> {error}
          </div>
        </Alert>
      </div>
    );
  }

  return (
    <div className="p-4 md:p-6 space-y-4 md:space-y-6 bg-gray-950">
      {/* Header */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl md:text-3xl font-bold text-white mb-2">
            Live Camera Snapshots
          </h1>
          <p className="text-gray-400">
            Monitor your cameras with live snapshots • {cameras.length} camera(s) configured
          </p>
        </div>
        
        <div className="flex gap-2">
          <Button
            onClick={stopDetectionForAll}
            disabled={!globalDetectionActive}
            variant="outline"
            className="border-red-500 text-red-400 hover:bg-red-500/10"
          >
            Stop All
          </Button>
          <Button
            onClick={startDetectionForAll}
            disabled={globalDetectionActive}
            className="bg-green-600 hover:bg-green-700 text-white"
          >
            Start Detection for All
          </Button>
        </div>
      </div>

      {/* Info Alert */}
      <Alert className="border-blue-500/50 bg-blue-500/10">
        <CameraIcon className="h-4 w-4 text-blue-400" />
        <div className="text-blue-400">
          <strong>RTSP Stream Support</strong>
          <p className="mt-1 text-sm text-blue-300">
            RTSP streams are being converted for browser compatibility. If you experience issues, ensure your camera supports H.264 encoding and check network connectivity.
          </p>
        </div>
      </Alert>

      {/* Camera Grid */}
      {cameras.length > 0 ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {cameras.map((camera) => (
            <CameraSnapshot key={camera.id} camera={camera} />
          ))}
        </div>
      ) : (
        <div className="text-center py-12">
          <CameraIcon className="h-16 w-16 text-gray-600 mx-auto mb-4" />
          <h3 className="text-xl font-semibold text-white mb-2">
            No Cameras Configured
          </h3>
          <p className="text-gray-400 mb-6">
            Add cameras in the Camera Config tab to start monitoring.
          </p>
          <Button
            onClick={() => onNavigateToTab?.('config')}
            className="bg-blue-600 hover:bg-blue-700 text-white"
          >
            <CameraIcon className="h-4 w-4 mr-2" />
            Configure Cameras
          </Button>
        </div>
      )}
    </div>
  );
}
