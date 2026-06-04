import React, { useRef, useEffect, useState } from 'react';
import { Play, Pause, RefreshCw, AlertTriangle } from 'lucide-react';
import { Button } from './ui/button';

interface RTSPVideoPlayerProps {
  cameraId: string;
  rtspUrl: string;
  name: string;
  isActive: boolean;
}

const RTSPVideoPlayer: React.FC<RTSPVideoPlayerProps> = ({
  cameraId,
  rtspUrl,
  name,
  isActive
}) => {
  const imgRef = useRef<HTMLImageElement>(null);
  const [status, setStatus] = useState<'loading' | 'playing' | 'error' | 'stopped'>('stopped');
  const [error, setError] = useState<string>('');
  const intervalRef = useRef<NodeJS.Timeout | null>(null);

  const startStream = async () => {
    if (!isActive) return;
    
    setStatus('loading');
    setError('');
    
    try {
      // Start snapshot stream from backend using RTSP URL
      const updateSnapshot = async () => {
        try {
          const token = localStorage.getItem('csense_auth_token');
          
          // Create a proxy request to convert RTSP to HTTP snapshot
          const response = await fetch('/api/camera/snapshot', {
            method: 'POST',
            headers: {
              'Authorization': `Bearer ${token}`,
              'Content-Type': 'application/json'
            },
            body: JSON.stringify({
              rtsp_url: rtspUrl,
              camera_id: cameraId
            })
          });
          
          console.log('📸 Snapshot request:', {
            url: '/api/camera/snapshot',
            rtsp_url: rtspUrl,
            camera_id: cameraId,
            token: token ? 'present' : 'missing'
          });
          
          if (response.ok) {
            const blob = await response.blob();
            const imageUrl = URL.createObjectURL(blob);
            
            if (imgRef.current) {
              imgRef.current.src = imageUrl;
              setStatus('playing');
            }
            
            // Clean up previous URL
            setTimeout(() => URL.revokeObjectURL(imageUrl), 1000);
          } else {
            throw new Error(`HTTP ${response.status}: ${response.statusText}`);
          }
        } catch (error: any) {
          console.error('Snapshot update failed:', error);
          setStatus('error');
          setError(error.message || 'Stream failed');
        }
      };
      
      // Initial snapshot
      await updateSnapshot();
      
      // Set up interval for continuous snapshots (1 FPS)
      intervalRef.current = setInterval(updateSnapshot, 1000);
      
    } catch (err: any) {
      console.error('Stream start error:', err);
      setStatus('error');
      setError(err.message || 'Failed to start stream');
    }
  };

  const stopStream = () => {
    if (intervalRef.current) {
      clearInterval(intervalRef.current);
      intervalRef.current = null;
    }
    
    if (imgRef.current) {
      imgRef.current.src = '';
    }
    
    setStatus('stopped');
    setError('');
  };

  useEffect(() => {
    if (isActive) {
      startStream();
    } else {
      stopStream();
    }
    
    return () => {
      stopStream();
    };
  }, [isActive, cameraId]);

  return (
    <div className="relative bg-black rounded-lg overflow-hidden aspect-video">
      <img
        ref={imgRef}
        className="w-full h-full object-cover"
        alt={`${name} live feed`}
      />
      
      {/* Status Overlay */}
      <div className="absolute top-2 left-2 bg-black/70 px-2 py-1 rounded text-xs text-white">
        {status}
      </div>
      
      {/* Camera Name */}
      <div className="absolute top-2 right-2 bg-black/70 px-2 py-1 rounded text-xs text-white">
        {name}
      </div>
      
      {/* Controls */}
      <div className="absolute bottom-2 left-2 flex gap-1">
        <Button
          size="sm"
          variant="outline"
          onClick={status === 'playing' ? stopStream : startStream}
          className="h-8 w-8 p-0 bg-black/70 border-gray-600"
        >
          {status === 'playing' ? 
            <Pause className="h-3 w-3" /> : 
            <Play className="h-3 w-3" />
          }
        </Button>
        <Button
          size="sm"
          variant="outline"
          onClick={() => startStream()}
          className="h-8 w-8 p-0 bg-black/70 border-gray-600"
        >
          <RefreshCw className="h-3 w-3" />
        </Button>
      </div>
      
      {/* Error State */}
      {status === 'error' && (
        <div className="absolute inset-0 flex items-center justify-center bg-black/80">
          <div className="text-center text-white">
            <AlertTriangle className="h-8 w-8 text-red-500 mx-auto mb-2" />
            <p className="text-sm">{error || 'Stream unavailable'}</p>
            <Button
              size="sm"
              variant="outline"
              onClick={() => startStream()}
              className="mt-2 border-gray-600"
            >
              <RefreshCw className="h-4 w-4 mr-2" />
              Retry
            </Button>
          </div>
        </div>
      )}
      
      {/* Loading State */}
      {status === 'loading' && (
        <div className="absolute inset-0 flex items-center justify-center bg-black/80">
          <div className="text-center text-white">
            <RefreshCw className="h-8 w-8 animate-spin mx-auto mb-2" />
            <p className="text-sm">Connecting to camera...</p>
          </div>
        </div>
      )}
    </div>
  );
};

export default RTSPVideoPlayer;