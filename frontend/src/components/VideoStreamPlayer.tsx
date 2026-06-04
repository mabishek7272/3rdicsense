import { useState, useRef, useEffect } from 'react';
import { Card, CardContent } from './ui/card';
import { Button } from './ui/button';
import { Badge } from './ui/badge';
import {
  Play,
  Square,
  Volume2,
  VolumeX,
  Maximize2,
  AlertTriangle,
  Camera,
  Wifi,
  WifiOff,
  ExternalLink,
  RefreshCw,
  X
} from 'lucide-react';
import { testCameraConnection, getCameraConnectionSuggestions } from '../utils/cameraTest';

interface VideoStreamPlayerProps {
  camera: {
    id: string;
    name: string;
    streamUrl: string;
    detectionType: string;
    detectionActive?: boolean;
    status?: string;
  };
  onStartDetection: () => void;
  onStopDetection: () => void;
  isDetectionActive: boolean;
}

export function VideoStreamPlayer({
  camera,
  onStartDetection,
  onStopDetection,
  isDetectionActive
}: VideoStreamPlayerProps) {
  const [isStreamLoading, setIsStreamLoading] = useState(true);
  const [streamError, setStreamError] = useState<string | null>(null);
  const [isMuted, setIsMuted] = useState(true);
  const [isFullscreen, setIsFullscreen] = useState(false);
  const [isFullscreenLoading, setIsFullscreenLoading] = useState(false);
  const imgRef = useRef<HTMLImageElement>(null);
  const fullscreenImgRef = useRef<HTMLImageElement>(null);
  const containerRef = useRef<HTMLDivElement>(null);
  const [streamActive, setStreamActive] = useState(false);
  const [connectionSuggestions, setConnectionSuggestions] = useState<string[]>([]);

  // Video stream URL for display - always use direct camera URL for live viewing
  const videoStreamUrl = camera.streamUrl;

  // Handle fullscreen functionality
  const toggleFullscreen = () => {
    if (isFullscreen) {
      // Exit fullscreen
      setIsFullscreen(false);
      setIsFullscreenLoading(false);
    } else {
      // Enter fullscreen
      setIsFullscreen(true);
      setIsFullscreenLoading(true);
    }
  };

  // Listen for fullscreen changes and keyboard events
  useEffect(() => {
    const handleKeyDown = (event: KeyboardEvent) => {
      if ((event.key === 'Escape' || event.key === 'f' || event.key === 'F') && isFullscreen) {
        setIsFullscreen(false);
      }
    };

    if (isFullscreen) {
      document.addEventListener('keydown', handleKeyDown);
      // Prevent body scroll when in fullscreen
      document.body.style.overflow = 'hidden';
    } else {
      document.body.style.overflow = 'unset';
    }

    return () => {
      document.removeEventListener('keydown', handleKeyDown);
      document.body.style.overflow = 'unset';
    };
  }, [isFullscreen]);

  // Test camera connection
  const handleTestConnection = async () => {
    console.log(`🧪 Testing connection for camera: ${camera.name}`);
    const result = await testCameraConnection(videoStreamUrl);

    if (!result.success) {
      const suggestions = getCameraConnectionSuggestions(videoStreamUrl, result.error);
      setConnectionSuggestions(suggestions);
      console.log(`❌ Connection test failed:`, result);
      console.log(`💡 Suggestions:`, suggestions);
    } else {
      console.log(`✅ Connection test passed:`, result);
      setConnectionSuggestions([]);
    }
  };

  useEffect(() => {
    setIsStreamLoading(true);
    setStreamError(null);
    setStreamActive(false);

    console.log(`🎥 Loading stream for camera ${camera.name}:`, videoStreamUrl);

    if (imgRef.current) {
      const img = imgRef.current;

      const handleLoad = () => {
        console.log(`✅ Stream loaded successfully for ${camera.name}`);
        setIsStreamLoading(false);
        setStreamError(null);
        setStreamActive(true);
      };

      const handleError = (event: Event) => {
        console.error(`❌ Stream failed to load for ${camera.name}:`, event);
        console.error(`❌ Stream URL: ${videoStreamUrl}`);
        setIsStreamLoading(false);
        setStreamError(`Cannot connect to camera stream at ${videoStreamUrl.replace(/^https?:\/\//, '')}`);
        setStreamActive(false);

        // Automatically get suggestions when stream fails
        const suggestions = getCameraConnectionSuggestions(videoStreamUrl, 'Stream load failed');
        setConnectionSuggestions(suggestions);
      };

      img.addEventListener('load', handleLoad);
      img.addEventListener('error', handleError);

      // Set the stream source with a small delay to ensure proper loading
      setTimeout(() => {
        if (img) {
          img.src = videoStreamUrl;
        }
      }, 100);

      return () => {
        img.removeEventListener('load', handleLoad);
        img.removeEventListener('error', handleError);
      };
    }
  }, [camera.streamUrl, camera.id]);

  const handleToggleDetection = () => {
    if (isDetectionActive) {
      onStopDetection();
    } else {
      onStartDetection();
    }
  };

  const getDetectionTypeColor = (type: string) => {
    switch (type) {
      case 'fall-detection': return 'bg-blue-600';
      case 'fire-smoke': return 'bg-red-600';
      case 'anpr': return 'bg-green-600';
      default: return 'bg-gray-600';
    }
  };

  const getDetectionTypeIcon = (type: string) => {
    switch (type) {
      case 'fall-detection': return '🛡️';
      case 'fire-smoke': return '🔥';
      case 'anpr': return '🚗';
      default: return '📹';
    }
  };

  return (
    <>
      {/* Fullscreen Modal Overlay */}
      {isFullscreen && (
        <div className="fixed inset-0 z-50 bg-black flex items-center justify-center">
          <div className="relative w-full h-full flex items-center justify-center">
            {/* Fullscreen Video */}
            <img
              ref={fullscreenImgRef}
              alt={`Live stream from ${camera.name}`}
              className="max-w-full max-h-full object-contain"
              src={videoStreamUrl}
              onLoad={() => {
                console.log('Fullscreen image loaded');
                setIsFullscreenLoading(false);
              }}
              onError={() => {
                console.log('Fullscreen image error');
                setIsFullscreenLoading(false);
              }}
              onLoadStart={() => setIsFullscreenLoading(true)}
            />

            {/* Fullscreen Controls */}
            <div className="absolute top-4 right-4 flex gap-2">
              {/* Live indicator in fullscreen */}
              {streamActive && (
                <Badge className="bg-red-600 text-white animate-pulse">
                  <Wifi className="h-3 w-3 mr-1" />
                  LIVE
                </Badge>
              )}
              <Button
                variant="outline"
                size="sm"
                onClick={(e) => {
                  e.preventDefault();
                  e.stopPropagation();
                  console.log('Exit fullscreen clicked for camera:', camera.name);
                  setIsFullscreen(false);
                  setIsFullscreenLoading(false);
                }}
                className="bg-black bg-opacity-50 border-white text-white hover:bg-white hover:bg-opacity-20"
              >
                <X className="h-4 w-4 mr-1" />
                Exit Fullscreen
              </Button>
            </div>

            {/* Fullscreen Info */}
            <div className="absolute bottom-4 left-4">
              <div className="bg-black bg-opacity-50 rounded-lg p-3">
                <h3 className="text-white font-semibold">{camera.name}</h3>
                <p className="text-gray-300 text-sm">{camera.detectionType}</p>
                {isDetectionActive && (
                  <Badge className={`${getDetectionTypeColor(camera.detectionType)} text-white mt-2`}>
                    {getDetectionTypeIcon(camera.detectionType)} DETECTING
                  </Badge>
                )}
                <div className="mt-2 text-xs text-gray-400">
                  <p>Press ESC or F to exit fullscreen</p>
                </div>
              </div>
            </div>

            {/* Loading indicator for fullscreen */}
            {isFullscreenLoading && (
              <div className="absolute inset-0 flex items-center justify-center">
                <div className="text-center">
                  <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-500 mx-auto mb-4"></div>
                  <p className="text-white text-lg">Loading stream...</p>
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Regular Card View */}
      <Card className="bg-gray-900 border-gray-800 overflow-hidden">
        <CardContent className="p-0">
          {/* Video Stream Area */}
          <div
            ref={containerRef}
            className="relative bg-gray-800 aspect-video"
          >
            {isStreamLoading && (
              <div className="absolute inset-0 flex items-center justify-center">
                <div className="text-center">
                  <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500 mx-auto mb-2"></div>
                  <p className="text-gray-400 text-sm">Loading stream...</p>
                </div>
              </div>
            )}

            {streamError && (
              <div className="absolute inset-0 flex items-center justify-center">
                <div className="text-center p-4">
                  <AlertTriangle className="h-12 w-12 text-red-500 mx-auto mb-2" />
                  <p className="text-gray-400 text-sm mb-3">{streamError}</p>

                  <div className="flex gap-2 justify-center mb-3">
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => {
                        setIsStreamLoading(true);
                        setStreamError(null);
                        setStreamActive(false);
                        if (imgRef.current) {
                          imgRef.current.src = '';
                          setTimeout(() => {
                            if (imgRef.current) {
                              imgRef.current.src = videoStreamUrl;
                            }
                          }, 100);
                        }
                      }}
                    >
                      <RefreshCw className="h-4 w-4 mr-1" />
                      Retry
                    </Button>
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={() => window.open(videoStreamUrl, '_blank')}
                    >
                      <ExternalLink className="h-4 w-4 mr-1" />
                      Test in Browser
                    </Button>
                    <Button
                      variant="outline"
                      size="sm"
                      onClick={handleTestConnection}
                    >
                      🧪 Diagnose
                    </Button>
                  </div>

                  {connectionSuggestions.length > 0 && (
                    <div className="bg-gray-800 rounded p-3 text-left max-w-md">
                      <p className="text-yellow-400 text-xs font-medium mb-2">💡 Troubleshooting Tips:</p>
                      <ul className="text-xs text-gray-300 space-y-1">
                        {connectionSuggestions.slice(0, 3).map((suggestion, index) => (
                          <li key={index} className="flex items-start">
                            <span className="mr-1">•</span>
                            <span>{suggestion}</span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              </div>
            )}

            {!streamError && !isFullscreen && (
              <div className="relative group">
                <img
                  ref={imgRef}
                  alt={`Live stream from ${camera.name}`}
                  className="w-full h-full object-cover cursor-pointer transition-all duration-200 hover:scale-105"
                  style={{ display: isStreamLoading ? 'none' : 'block' }}
                  onClick={toggleFullscreen}
                  title="Click to view fullscreen"
                />

                {/* Fullscreen hover overlay */}
                {streamActive && (
                  <div className="absolute inset-0 bg-black bg-opacity-0 group-hover:bg-opacity-30 transition-all duration-200 flex items-center justify-center opacity-0 group-hover:opacity-100">
                    <div className="bg-black bg-opacity-50 rounded-lg p-3 transform scale-75 group-hover:scale-100 transition-transform duration-200">
                      <Maximize2 className="h-8 w-8 text-white" />
                      <p className="text-white text-sm mt-1 text-center">Click for fullscreen</p>
                    </div>
                  </div>
                )}
              </div>
            )}

            {/* Live indicator - only show when not in fullscreen */}
            {streamActive && !isFullscreen && (
              <div className="absolute top-2 left-2">
                <Badge className="bg-red-600 text-white animate-pulse">
                  <Wifi className="h-3 w-3 mr-1" />
                  LIVE
                </Badge>
              </div>
            )}

            {/* Detection status - only show when not in fullscreen */}
            {isDetectionActive && !isFullscreen && (
              <div className="absolute top-2 right-2">
                <Badge className={`${getDetectionTypeColor(camera.detectionType)} text-white`}>
                  {getDetectionTypeIcon(camera.detectionType)} DETECTING
                </Badge>
              </div>
            )}

            {/* Connection status */}
            {!streamActive && !isStreamLoading && !streamError && (
              <div className="absolute top-2 right-2">
                <Badge variant="outline" className="text-gray-400 border-gray-400">
                  <WifiOff className="h-3 w-3 mr-1" />
                  OFFLINE
                </Badge>
              </div>
            )}

            {/* Video controls overlay - only show when not in fullscreen */}
            {!isFullscreen && (
              <div className="absolute bottom-2 left-2 right-2">
                <div className="flex items-center justify-between bg-black bg-opacity-50 rounded px-2 py-1">
                  <div className="flex items-center gap-2">
                    <Button
                      variant="ghost"
                      size="sm"
                      className="text-white hover:bg-white hover:bg-opacity-20"
                      onClick={() => setIsMuted(!isMuted)}
                    >
                      {isMuted ? <VolumeX className="h-4 w-4" /> : <Volume2 className="h-4 w-4" />}
                    </Button>
                  </div>

                  <div className="flex items-center gap-2">
                    <Button
                      variant="ghost"
                      size="sm"
                      className="text-white hover:bg-white hover:bg-opacity-20"
                      onClick={toggleFullscreen}
                      title="Enter fullscreen"
                    >
                      <Maximize2 className="h-4 w-4" />
                    </Button>
                  </div>
                </div>
              </div>
            )}
          </div>

          {/* Camera Info and Controls */}
          <div className="p-4 space-y-3">
            {/* Camera header */}
            <div className="flex items-center justify-between">
              <div>
                <h3 className="text-lg font-semibold text-white flex items-center gap-2">
                  <Camera className="h-5 w-5" />
                  {camera.name}
                </h3>
                <p className="text-sm text-gray-400">
                  {camera.detectionType?.replace('-', ' ') || 'No detection'} • {camera.status || 'unknown'}
                </p>
                <p className="text-xs text-gray-500 truncate" title={videoStreamUrl}>
                  Stream: {videoStreamUrl}
                </p>
                <p className="text-xs text-gray-500">
                  Status: {streamActive ? '🟢 Connected' : streamError ? '🔴 Error' : '🟡 Loading...'}
                </p>
              </div>
            </div>

            {/* Detection controls */}
            <div className="flex gap-2">
              <Button
                onClick={handleToggleDetection}
                className={`flex-1 ${isDetectionActive
                  ? 'bg-red-600 hover:bg-red-700'
                  : 'bg-green-600 hover:bg-green-700'
                  }`}
                disabled={!streamActive}
              >
                {isDetectionActive ? (
                  <>
                    <Square className="mr-2 h-4 w-4" />
                    Stop Detection
                  </>
                ) : (
                  <>
                    <Play className="mr-2 h-4 w-4" />
                    Start Detection
                  </>
                )}
              </Button>
            </div>

            {/* Stream info */}
            <div className="text-xs text-gray-500 space-y-1">
              <div>Stream: {camera.streamUrl.substring(0, 40)}...</div>
              <div>Detection: {camera.detectionType} on port {
                camera.detectionType === 'fall-detection' ? '8004' :
                  camera.detectionType === 'fire-smoke' ? '8001' :
                    camera.detectionType === 'anpr' ? '8003' : 'unknown'
              }</div>
            </div>
          </div>
        </CardContent>
      </Card>
    </>
  );
}
