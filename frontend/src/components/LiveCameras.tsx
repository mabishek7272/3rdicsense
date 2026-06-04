import { useState, useEffect } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from './ui/card';
import { Button } from './ui/button';
import { Alert } from './ui/alert';
import { apiService } from '../services/api';
import RTSPVideoPlayer from './RTSPVideoPlayer';
import { 
  Camera, 
  Play,
  RefreshCw, 
  Wifi, 
  WifiOff,
  Settings,
  Square,
  Loader2
} from 'lucide-react';

interface CameraType {
  id: string;
  name: string;
  streamUrl: string;
  detectionType: string;
  enabled: boolean;
  ip?: string;
  port?: number;
  username?: string;
  password?: string;
  protocol?: string;
  status?: string;
  location?: string;
}

interface LiveCamerasProps {
  setupData: any;
  onAddAlert: (alert: any) => void;
  startDetection?: (cameraIp: string, cameraId: string) => Promise<any>;
  stopDetection?: () => Promise<any>;
  detectionActive?: boolean;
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
      
      console.log('✅ Detection started:', response);
      setIsDetectionActive(true);
      
      // Update localStorage to reflect detection state
      const savedCameras = localStorage.getItem('csense-cameras');
      if (savedCameras) {
        const cameras = JSON.parse(savedCameras);
        const updatedCameras = cameras.map((cam: any) => 
          cam.id === camera.id ? { ...cam, detectionActive: true } : cam
        );
        localStorage.setItem('csense-cameras', JSON.stringify(updatedCameras));
      }
      
    } catch (error) {
      console.error('❌ Failed to start detection:', error);
      alert(`Failed to start detection: ${error}`);
    } finally {
      setIsLoading(false);
    }
  };

  const handleStopDetection = async () => {
    setIsLoading(true);
    try {
      console.log('⏹️ Stopping detection for camera:', camera);
      
      const response = await apiService.stopDetection(
        camera.id
      );
      
      console.log('✅ Detection stopped:', response);
      setIsDetectionActive(false);
      
      // Update localStorage to reflect detection state
      const savedCameras = localStorage.getItem('csense-cameras');
      if (savedCameras) {
        const cameras = JSON.parse(savedCameras);
        const updatedCameras = cameras.map((cam: any) => 
          cam.id === camera.id ? { ...cam, detectionActive: false } : cam
        );
        localStorage.setItem('csense-cameras', JSON.stringify(updatedCameras));
      }
      
    } catch (error) {
      console.error('❌ Failed to stop detection:', error);
      alert(`Failed to stop detection: ${error}`);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <Button
      size="sm"
      onClick={isDetectionActive ? handleStopDetection : handleStartDetection}
      disabled={isLoading}
      className={`flex items-center gap-2 ${
        isDetectionActive 
          ? 'bg-red-600 hover:bg-red-700 text-white' 
          : 'bg-green-600 hover:bg-green-700 text-white'
      }`}
    >
      {isLoading ? (
        <Loader2 className="h-4 w-4 animate-spin" />
      ) : isDetectionActive ? (
        <Square className="h-4 w-4" />
      ) : (
        <Play className="h-4 w-4" />
      )}
      {isLoading 
        ? 'Processing...' 
        : isDetectionActive 
          ? 'Stop Detection' 
          : 'Start Detection'
      }
    </Button>
  );
};



export function LiveCameras({
  setupData
}: LiveCamerasProps) {
  const [cameras, setCameras] = useState<CameraType[]>([]);
  const [activeStreams, setActiveStreams] = useState<Set<string>>(new Set());
  const [loading, setLoading] = useState(true);

  // Load cameras from backend API
  useEffect(() => {
    const loadCameras = async () => {
      try {
        const token = localStorage.getItem('csense_auth_token');
        const response = await fetch('/api/cameras', {
          headers: {
            'Authorization': `Bearer ${token}`,
            'Content-Type': 'application/json'
          }
        });
        
        if (response.ok) {
          const data = await response.json();
          const backendCameras = data.cameras.map((cam: any) => ({
            id: cam.id,
            name: cam.name,
            streamUrl: cam.rtsp_url,
            detectionType: 'fire-smoke',
            enabled: true,
            ip: cam.rtsp_url.split('@')[1]?.split(':')[0] || 'unknown',
            port: 554,
            username: 'admin',
            password: '***',
            protocol: 'rtsp',
            status: cam.status || 'online',
            location: `Channel ${cam.channel}`
          }));
          setCameras(backendCameras);
        } else {
          console.error('Failed to load cameras from backend');
          // Fallback to localStorage
          loadCamerasFromLocalStorage();
        }
      } catch (error) {
        console.error('Error loading cameras from backend:', error);
        // Fallback to localStorage
        loadCamerasFromLocalStorage();
      } finally {
        setLoading(false);
      }
    };
    
    const loadCamerasFromLocalStorage = () => {
      let allCameras: CameraType[] = [];
      
      // Load from localStorage (from CameraManager)
      const savedCameras = localStorage.getItem('csense-cameras');
      if (savedCameras) {
        try {
          const parsed = JSON.parse(savedCameras);
          allCameras = parsed.map((cam: any) => ({
            id: cam.id,
            name: cam.name,
            streamUrl: cam.streamUrl,
            detectionType: cam.detectionType || cam.useCases?.[0] || 'fall-detection',
            enabled: cam.isActive !== false,
            ip: cam.ip,
            port: cam.port,
            username: cam.username,
            password: cam.password,
            protocol: cam.protocol,
            status: cam.connectionStatus === 'connected' ? 'online' : 'offline',
            location: cam.location
          }));
        } catch (error) {
          console.error('Error loading cameras from localStorage:', error);
        }
      }
      
      // Also include any cameras from setupData
      if (setupData?.cameras) {
        const setupCameras = setupData.cameras.filter((cam: any) => 
          !allCameras.find(existing => existing.id === cam.id)
        );
        allCameras = [...allCameras, ...setupCameras];
      }
      
      setCameras(allCameras);
    };
    
    loadCameras();
  }, [setupData]);

  const toggleStream = (cameraId: string) => {
    setActiveStreams(prev => {
      const newSet = new Set(prev);
      if (newSet.has(cameraId)) {
        newSet.delete(cameraId);
      } else {
        newSet.add(cameraId);
      }
      return newSet;
    });
  };

  const toggleAllStreams = () => {
    if (activeStreams.size === cameras.length) {
      setActiveStreams(new Set());
    } else {
      setActiveStreams(new Set(cameras.map(cam => cam.id)));
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <RefreshCw className="h-8 w-8 animate-spin text-blue-500" />
        <span className="ml-2 text-white">Loading cameras...</span>
      </div>
    );
  }

  if (cameras.length === 0) {
    return (
      <Card className="bg-gray-800 border-gray-700">
        <CardContent className="text-center py-12">
          <Camera className="h-12 w-12 text-gray-500 mx-auto mb-4" />
          <h3 className="text-white text-lg mb-2">No Cameras Available</h3>
          <p className="text-gray-400 mb-4">
            Add cameras through the Camera Config page to start monitoring.
          </p>
          <Button
            onClick={() => window.location.href = '#config'}
            className="bg-blue-600 hover:bg-blue-700"
          >
            <Settings className="h-4 w-4 mr-2" />
            Configure Cameras
          </Button>
        </CardContent>
      </Card>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-white">Live Camera Feeds</h2>
          <p className="text-gray-400">
            Monitor your cameras in real-time • {cameras.length} camera(s) configured
          </p>
        </div>
        <div className="flex gap-2">
          <Button
            variant="outline"
            onClick={toggleAllStreams}
            className="border-gray-600"
          >
            {activeStreams.size === cameras.length ? 'Stop All' : 'Start All'}
          </Button>
          <Button
            onClick={async () => {
              for (const cam of cameras) {
                if (activeStreams.has(cam.id)) {
                  try {
                    await apiService.startDetection(
                      cam.streamUrl,
                      cam.id,
                      cam.detectionType as any
                    );
                    console.log(`✅ Detection started for ${cam.name}`);
                  } catch (error) {
                    console.error(`❌ Failed to start detection for ${cam.name}:`, error);
                  }
                }
              }
            }}
            className="bg-green-600 hover:bg-green-700"
            disabled={activeStreams.size === 0}
          >
            Start Detection for All
          </Button>
        </div>
      </div>

      {/* RTSP Info Alert */}
      <Alert className="border-blue-500/50 bg-blue-500/10">
        <Camera className="h-4 w-4 text-blue-400" />
        <div className="text-blue-400">
          <div className="font-medium">RTSP Stream Support</div>
          <div className="text-sm mt-1">
            RTSP streams are being converted for browser compatibility. If you experience issues, 
            ensure your camera supports H.264 encoding and check network connectivity.
          </div>
        </div>
      </Alert>

      {/* Camera Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {cameras.map((camera) => (
          <Card key={camera.id} className="bg-gray-800 border-gray-700">
            <CardHeader className="pb-3">
              <div className="flex items-center justify-between">
                <div>
                  <CardTitle className="text-white text-sm">{camera.name}</CardTitle>
                  <p className="text-gray-400 text-xs">
                    {camera.location} • {camera.protocol?.toUpperCase() || 'RTSP'}
                  </p>
                </div>
                <Button
                  size="sm"
                  variant="outline"
                  onClick={() => toggleStream(camera.id)}
                  className={`border-gray-600 ${
                    activeStreams.has(camera.id) 
                      ? 'bg-green-600 text-white' 
                      : ''
                  }`}
                >
                  {activeStreams.has(camera.id) ? 'Stop' : 'Start'}
                </Button>
              </div>
            </CardHeader>
            <CardContent className="p-3">
              <RTSPVideoPlayer 
                cameraId={camera.id}
                rtspUrl={camera.streamUrl}
                name={camera.name}
                isActive={activeStreams.has(camera.id)} 
              />
              
              {/* Camera Details and Controls */}
              <div className="mt-3 space-y-3">
                <div className="text-xs text-gray-400 space-y-1">
                  <div>Stream: {camera.streamUrl}</div>
                  <div>Detection: {camera.detectionType}</div>
                  <div className="flex items-center gap-2">
                    <span>Status:</span>
                    <span className={`flex items-center gap-1 ${
                      camera.status === 'online' ? 'text-green-400' : 'text-red-400'
                    }`}>
                      {camera.status === 'online' ? 
                        <Wifi className="h-3 w-3" /> : 
                        <WifiOff className="h-3 w-3" />
                      }
                      {camera.status || 'unknown'}
                    </span>
                  </div>
                </div>
                
                {/* Detection Controls */}
                <div className="flex gap-2">
                  <CameraDetectionButton camera={camera} />
                </div>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}