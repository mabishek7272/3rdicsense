import React, { useState, useRef, useEffect } from 'react';
import { Play, Pause, Volume2, VolumeX, Maximize, X } from 'lucide-react';

interface LiveStreamViewerProps {
  rtspUrl: string;
  cameraName: string;
  cameraId?: string;
  onClose: () => void;
}

const LiveStreamViewer: React.FC<LiveStreamViewerProps> = ({ rtspUrl, cameraName, cameraId, onClose }) => {
  const [isPlaying, setIsPlaying] = useState(false);
  const [isMuted, setIsMuted] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [streamType, setStreamType] = useState<'hls' | 'mjpeg' | 'websocket'>('hls');
  const [streamUrl, setStreamUrl] = useState<string>('');
  const videoRef = useRef<HTMLVideoElement>(null);
  const wsRef = useRef<WebSocket | null>(null);

  useEffect(() => {
    // Determine best stream type and URL
    const webStreamUrl = convertRtspToWebStream(rtspUrl);
    setStreamUrl(webStreamUrl);
    
    if (webStreamUrl.includes('/hls/')) {
      setStreamType('hls');
    } else if (webStreamUrl.includes('/ws/')) {
      setStreamType('websocket');
    } else {
      setStreamType('mjpeg');
    }
  }, [rtspUrl]);

  const startStream = async () => {
    try {
      setError(null);
      
      if (streamType === 'websocket') {
        await startWebSocketStream();
      } else if (streamType === 'hls') {
        await startHLSStream();
      } else {
        await startMJPEGStream();
      }
      
      setIsPlaying(true);
    } catch (err) {
      setError('Failed to start stream. Try opening in VLC player.');
      console.error('Stream error:', err);
    }
  };

  const startWebSocketStream = async () => {
    const hostname = extractHostname(rtspUrl);
    const wsUrl = `wss://stream.csense.airivu.in/ws/${hostname}`;
    
    wsRef.current = new WebSocket(wsUrl);
    
    wsRef.current.onmessage = (event) => {
      const data = JSON.parse(event.data);
      if (data.type === 'frame' && videoRef.current) {
        // Display base64 image
        const img = new Image();
        img.onload = () => {
          const canvas = document.createElement('canvas');
          canvas.width = img.width;
          canvas.height = img.height;
          const ctx = canvas.getContext('2d');
          ctx?.drawImage(img, 0, 0);
          
          // Update video element if it's a canvas-compatible element
          if (videoRef.current) {
            videoRef.current.poster = `data:image/jpeg;base64,${data.data}`;
          }
        };
        img.src = `data:image/jpeg;base64,${data.data}`;
      }
    };
    
    wsRef.current.onerror = () => {
      throw new Error('WebSocket connection failed');
    };
  };

  const startHLSStream = async () => {
    if (videoRef.current) {
      videoRef.current.src = streamUrl;
      await videoRef.current.play();
    }
  };

  const startMJPEGStream = async () => {
    if (videoRef.current) {
      videoRef.current.src = streamUrl;
      await videoRef.current.play();
    }
  };

  const extractHostname = (rtsp: string): string => {
    try {
      const url = new URL(rtsp);
      return url.hostname.replace('.csense', '');
    } catch {
      return rtsp.split('@')[1]?.split(':')[0] || rtsp.split('//')[1]?.split(':')[0] || '';
    }
  };

  const stopStream = async () => {
    // Stop local video/websocket
    if (videoRef.current) {
      videoRef.current.pause();
      videoRef.current.src = '';
    }
    
    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }
    
    setIsPlaying(false);

    // Call backend to stop edge device stream
    if (cameraId) {
      try {
        const token = localStorage.getItem('csense_auth_token');
        await fetch(`/api/cameras/${cameraId}/stop-stream`, {
          method: 'POST',
          headers: {
            'Authorization': `Bearer ${token}`,
            'Content-Type': 'application/json'
          }
        });
        console.log('Stream stopped successfully');
      } catch (error) {
        console.error('Failed to stop stream:', error);
      }
    }
  };

  const toggleMute = () => {
    if (videoRef.current) {
      videoRef.current.muted = !videoRef.current.muted;
      setIsMuted(videoRef.current.muted);
    }
  };

  const openInVLC = () => {
    // Copy RTSP URL to clipboard and show instructions
    navigator.clipboard.writeText(rtspUrl);
    alert(`RTSP URL copied to clipboard!\n\nTo view in VLC:\n1. Open VLC Media Player\n2. Go to Media > Open Network Stream\n3. Paste: ${rtspUrl}\n4. Click Play`);
  };

  const convertRtspToWebStream = (rtsp: string): string => {
    try {
      // Extract hostname from RTSP URL
      const rtspUrl = new URL(rtsp);
      const hostname = rtspUrl.hostname;
      
      // Check if it's a DDNS hostname (.csense domain or cam- prefix)
      if (hostname.includes('.csense') || hostname.includes('cam-')) {
        const cleanHostname = hostname.replace('.csense', '');
        
        // Check if it's an RTSP URL with channel
        if (rtsp.includes('/Streaming/Channels/')) {
          const channelMatch = rtsp.match(/\/Streaming\/Channels\/(\d+)/);
          const channel = channelMatch ? channelMatch[1] : '101';
          return `https://stream.csense.airivu.in/hls/${cleanHostname}/${channel}`;
        }
        
        // For DVR channel streams
        if (rtsp.includes('/cam/realmonitor')) {
          const channelMatch = rtsp.match(/channel=(\d+)/);
          const channel = channelMatch ? channelMatch[1] : '1';
          return `https://stream.csense.airivu.in/hls/${cleanHostname}/${channel}`;
        }
        
        // For generic streams
        if (rtsp.includes('/stream')) {
          const streamMatch = rtsp.match(/\/stream(\d+)/);
          const stream = streamMatch ? streamMatch[1] : '1';
          return `https://stream.csense.airivu.in/hls/${cleanHostname}/${stream}`;
        }
        
        // Default HTTP stream
        return `https://stream.csense.airivu.in/stream/${cleanHostname}`;
      }
      
      // For regular IP addresses, use HTTP proxy with the IP
      const ip = hostname;
      if (rtsp.includes('rtsp://')) {
        // Try to convert RTSP to HTTP stream
        const pathMatch = rtsp.match(/:\d+\/(.+)$/);
        const path = pathMatch ? pathMatch[1] : 'video';
        return `https://stream.csense.airivu.in/http/${ip}/${path}`;
      }
      
      // Default fallback
      return `https://stream.csense.airivu.in/stream/${ip}`;
      
    } catch (error) {
      console.error('URL conversion error:', error);
      
      // Extract IP/hostname from string parsing as fallback
      const parts = rtsp.split('@');
      if (parts.length > 1) {
        const hostPart = parts[1].split(':')[0];
        return `https://stream.csense.airivu.in/stream/${hostPart}`;
      }
      
      // Final fallback
      return rtsp.replace('rtsp://', 'http://').replace(':554', ':8080');
    }
  };

  // Cleanup on component unmount
  useEffect(() => {
    const handleBeforeUnload = () => {
      if (cameraId) {
        navigator.sendBeacon(`/api/cameras/${cameraId}/stop-stream`, JSON.stringify({}));
      }
    };

    window.addEventListener('beforeunload', handleBeforeUnload);
    
    return () => {
      window.removeEventListener('beforeunload', handleBeforeUnload);
      // Stop stream when component unmounts
      if (cameraId) {
        stopStream();
      }
    };
  }, [cameraId]);

  return (
    <div className="fixed inset-0 bg-black bg-opacity-90 flex items-center justify-center z-50">
      <div className="bg-gray-900 rounded-lg p-4 w-full max-w-4xl mx-4">
        {/* Header */}
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-xl font-semibold text-white">{cameraName}</h3>
          <button
            onClick={async () => {
              await stopStream();
              onClose();
            }}
            className="text-gray-400 hover:text-white transition-colors"
          >
            <X className="w-6 h-6" />
          </button>
        </div>

        {/* Video Container */}
        <div className="relative bg-black rounded-lg overflow-hidden mb-4" style={{ aspectRatio: '16/9' }}>
          {error ? (
            <div className="absolute inset-0 flex items-center justify-center">
              <div className="text-center text-white">
                <p className="text-red-400 mb-4">{error}</p>
                <button
                  onClick={openInVLC}
                  className="bg-orange-600 hover:bg-orange-700 text-white px-4 py-2 rounded-lg"
                >
                  Open in VLC Player
                </button>
              </div>
            </div>
          ) : (
            <video
              ref={videoRef}
              className="w-full h-full object-cover"
              controls={false}
              muted={isMuted}
              onError={() => setError('Stream failed to load')}
            />
          )}

          {/* Controls Overlay */}
          <div className="absolute bottom-0 left-0 right-0 bg-gradient-to-t from-black/80 to-transparent p-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center space-x-3">
                <button
                  onClick={isPlaying ? stopStream : startStream}
                  className="bg-blue-600 hover:bg-blue-700 text-white p-2 rounded-full transition-colors"
                >
                  {isPlaying ? <Pause className="w-5 h-5" /> : <Play className="w-5 h-5" />}
                </button>
                
                <button
                  onClick={toggleMute}
                  className="text-white hover:text-gray-300 transition-colors"
                >
                  {isMuted ? <VolumeX className="w-5 h-5" /> : <Volume2 className="w-5 h-5" />}
                </button>
              </div>

              <div className="flex items-center space-x-3">
                <button
                  onClick={openInVLC}
                  className="bg-orange-600 hover:bg-orange-700 text-white px-3 py-1 rounded text-sm transition-colors"
                >
                  Open in VLC
                </button>
              </div>
            </div>
          </div>
        </div>

        {/* Stream Info */}
        <div className="bg-gray-800 rounded-lg p-3">
          <div className="text-sm text-gray-400 mb-2">RTSP Stream URL:</div>
          <div className="text-xs text-green-400 font-mono bg-gray-900 p-2 rounded break-all">
            {rtspUrl}
          </div>
          <div className="text-xs text-gray-500 mt-2">
            💡 For best results, copy the URL and open in VLC Media Player
          </div>
        </div>
      </div>
    </div>
  );
};

export default LiveStreamViewer;