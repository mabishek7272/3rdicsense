import { useState, useEffect } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from './ui/card';
import { Button } from './ui/button';
import { Badge } from './ui/badge';
import { X, Flame, UserX, Car, Play, Square, Check, Plus, Minus, Users, Eye, AlertTriangle, Clock } from 'lucide-react';
import './UseCaseAnimations.css';
import { RestrictedAreaSetup } from './RestrictedAreaSetup';
import { IntrusionDetectionSetup } from './IntrusionDetectionSetup';

interface UseCaseSelectionModalProps {
  camera: {
    id: string;
    name: string;
    ip_address: string;
    rtsp_url?: string;
  };
  currentUsecase: string;
  isActive: boolean;
  onClose: () => void;
  onStartDetection: (cameraId: string, usecase: string) => Promise<void>;
  onStopDetection: (cameraId: string, usecase: string) => Promise<void>;
}

export function UseCaseSelectionModal({ 
  camera, 
  currentUsecase, 
  isActive, 
  onClose, 
  onStartDetection, 
  onStopDetection 
}: UseCaseSelectionModalProps) {
  const [activeUsecases, setActiveUsecases] = useState<Set<string>>(new Set());
  const [loading, setLoading] = useState(false);
  const [statusMessage, setStatusMessage] = useState<string>('');
  const [processingUsecases, setProcessingUsecases] = useState<Set<string>>(new Set());
  const [showRestrictedAreaSetup, setShowRestrictedAreaSetup] = useState(false);
  const [showIntrusionSetup, setShowIntrusionSetup] = useState(false);
  const [intrusionConfigured, setIntrusionConfigured] = useState<{[key: string]: boolean}>({});

  useEffect(() => {
    // Load current active detections for this camera
    loadActiveDetections();
    // Check if intrusion detection is configured
    checkIntrusionConfiguration();
  }, [camera.id]);

  const checkIntrusionConfiguration = async () => {
    try {
      const token = localStorage.getItem('csense_auth_token');
      const response = await fetch(`/api/detection/intrusion/config/${camera.id}`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      
      if (response.ok) {
        const data = await response.json();
        setIntrusionConfigured(prev => ({
          ...prev,
          [camera.id]: data.timezone !== undefined
        }));
      }
    } catch (error) {
      console.error('Failed to check intrusion configuration:', error);
    }
  };

  const loadActiveDetections = async () => {
    try {
      const token = localStorage.getItem('csense_auth_token');
      const response = await fetch('/api/detection/active', {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      
      if (response.ok) {
        const data = await response.json();
        const cameraDetections = new Set<string>();
        
        console.log('🔍 Modal: Loading active detections for camera:', camera.id);
        console.log('🔍 Modal: Available streams:', data.streams);
        
        // Extract camera ID for matching (handle different formats)
        const actualCameraId = camera.id.includes('_') ? 
          camera.id.split('_').slice(-1)[0] : camera.id;
        
        // Find all active detections for this camera
        Object.keys(data.streams || {}).forEach(streamId => {
          const stream = data.streams[streamId];
          
          // Try multiple matching strategies
          const streamCameraId = streamId.includes('_') ? streamId.split('_')[0] : streamId;
          
          console.log(`🔍 Modal: Comparing camera IDs - actual: ${actualCameraId}, stream: ${streamCameraId}, fullStreamId: ${streamId}`);
          
          // Match by camera ID or exact stream ID
          if (streamCameraId === actualCameraId || 
              streamId === camera.id || 
              streamId === actualCameraId) {
            console.log(`✅ Modal: Found active detection: ${stream.detection_type} for stream ${streamId}`);
            
            // Map backend detection names to frontend usecase IDs
            let usecaseId = stream.detection_type;
            switch(stream.detection_type) {
              case 'fire_detection':
              case 'fire-smoke':
                usecaseId = 'fire-detection';
                break;
              case 'fall_detection':
                usecaseId = 'fall-detection';
                break;
              case 'anpr':
              case 'license-plate':
                usecaseId = 'anpr';
                break;
              case 'worker_time_tracking':
                usecaseId = 'worker-time-tracking';
                break;
              case 'crowd_detection':
                usecaseId = 'crowd-detection';
                break;
              case 'restricted_area_violation':
                usecaseId = 'restricted-area';
                break;
              case 'theft_detection':
              case 'theft-detection':
                usecaseId = 'theft-detection';
                break;
              case 'enhanced_loitering':
              case 'enhanced-loitering':
                usecaseId = 'enhanced-loitering';
                break;
              case 'intrusion_detection':
              case 'intrusion-detection':
                usecaseId = 'intrusion-detection';
                break;
              case 'barista_analytics':
              case 'barista-analytics':
                usecaseId = 'barista-analytics';
                break;
              case 'atm_face_cover':
              case 'atm-face-cover':
                usecaseId = 'atm-face-cover';
                break;
              case 'ppe_hairnet_gloves':
              case 'ppe-hairnet-gloves':
                usecaseId = 'ppe-hairnet-gloves';
                break;
              case 'advanced_face_recognition':
              case 'advanced-face-recognition':
                usecaseId = 'advanced-face-recognition';
                break;
              case 'harassment_detection':
              case 'harassment-detection':
                usecaseId = 'harassment-detection';
                break;
            }
            
            cameraDetections.add(usecaseId);
          }
        });
        
        console.log('📊 Modal: Final active detections:', Array.from(cameraDetections));
        setActiveUsecases(cameraDetections);
        
        if (cameraDetections.size > 0) {
          setStatusMessage(`${cameraDetections.size} detection(s) currently active`);
        } else {
          setStatusMessage('No active detections');
        }
      } else {
        console.error('Failed to load active detections:', response.status, response.statusText);
        setStatusMessage('Failed to load detection status');
      }
    } catch (error) {
      console.error('Failed to load active detections:', error);
      setStatusMessage('Error loading detection status');
    }
  };

  const usecases = [
    {
      id: 'fire-detection',
      name: 'Fire & Smoke Detection',
      description: 'Detects fire and smoke in real-time for immediate emergency response',
      icon: Flame,
      color: 'text-red-500',
      bgColor: 'bg-red-500/10',
      borderColor: 'border-red-500/30',
      animation: 'flameDance'
    },
    {
      id: 'fall-detection',
      name: 'Fall Detection',
      description: 'Monitors for human falls and accidents, critical for elderly care',
      icon: UserX,
      color: 'text-orange-500',
      bgColor: 'bg-orange-500/10',
      borderColor: 'border-orange-500/30',
      animation: 'fallDown'
    },
    {
      id: 'anpr',
      name: 'License Plate Recognition',
      description: 'Automatic number plate recognition for vehicle identification',
      icon: Car,
      color: 'text-blue-500',
      bgColor: 'bg-blue-500/10',
      borderColor: 'border-blue-500/30',
      animation: 'recognitionScan'
    },
    {
      id: 'worker-time-tracking',
      name: 'Worker Time Tracking',
      description: 'Track worker entry/exit times using license plate recognition',
      icon: Car,
      color: 'text-green-500',
      bgColor: 'bg-green-500/10',
      borderColor: 'border-green-500/30',
      animation: 'recognitionScan'
    },
    {
      id: 'crowd-detection',
      name: 'Crowd Detection',
      description: 'Monitors crowd density and detects overcrowding situations',
      icon: Users,
      color: 'text-purple-500',
      bgColor: 'bg-purple-500/10',
      borderColor: 'border-purple-500/30',
      animation: 'crowdPulse'
    },
    {
      id: 'restricted-area',
      name: 'Restricted Area Detection',
      description: 'Detects unauthorized access to restricted zones',
      icon: AlertTriangle,
      color: 'text-yellow-500',
      bgColor: 'bg-yellow-500/10',
      borderColor: 'border-yellow-500/30',
      animation: 'alertPulse',
      requiresSetup: true
    },
    {
      id: 'theft-detection',
      name: 'Theft Detection',
      description: 'Detects potential theft by tracking people near vehicles',
      icon: AlertTriangle,
      color: 'text-red-600',
      bgColor: 'bg-red-600/10',
      borderColor: 'border-red-600/30',
      animation: 'alertPulse'
    },
    {
      id: 'enhanced-loitering',
      name: 'Enhanced Loitering Detection',
      description: 'Advanced detection of people staying in areas too long',
      icon: Clock,
      color: 'text-amber-500',
      bgColor: 'bg-amber-500/10',
      borderColor: 'border-amber-500/30',
      animation: 'crowdPulse'
    },
    {
      id: 'intrusion-detection',
      name: 'After-Hours Intrusion Detection',
      description: 'Detects unauthorized presence during restricted hours (21:00-06:00)',
      icon: Clock,
      color: 'text-purple-500',
      bgColor: 'bg-purple-500/10',
      borderColor: 'border-purple-500/30',
      animation: 'fallDown',
      requiresSetup: true
    },
    {
      id: 'barista-analytics',
      name: 'Barista Analytics',
      description: 'Headcount and time-spent tracking for retail/F&B environments',
      icon: Users,
      color: 'text-emerald-500',
      bgColor: 'bg-emerald-500/10',
      borderColor: 'border-emerald-500/30',
      animation: 'crowdPulse'
    },
    {
      id: 'atm-face-cover',
      name: 'ATM Face Cover Detection',
      description: 'Detect individuals wearing face covers near ATM kiosks',
      icon: UserX,
      color: 'text-red-500',
      bgColor: 'bg-red-500/10',
      borderColor: 'border-red-500/30',
      animation: 'alertPulse'
    },
    {
      id: 'ppe-hairnet-gloves',
      name: 'PPE Detection (Hairnet/Gloves)',
      description: 'Ensure workplace safety by detecting required personal protective equipment',
      icon: Check,
      color: 'text-blue-500',
      bgColor: 'bg-blue-500/10',
      borderColor: 'border-blue-500/30',
      animation: 'recognitionScan'
    },
    {
      id: 'advanced-face-recognition',
      name: 'Advanced Face Recognition',
      description: 'InsightFace powered high-accuracy facial recognition and tracking',
      icon: Eye,
      color: 'text-cyan-500',
      bgColor: 'bg-cyan-500/10',
      borderColor: 'border-cyan-500/30',
      animation: 'recognitionScan'
    },
    {
      id: 'harassment-detection',
      name: 'Women Harassment Detection',
      description: 'Spatio-temporal detection of harassment behaviors',
      icon: AlertTriangle,
      color: 'text-purple-600',
      bgColor: 'bg-purple-600/10',
      borderColor: 'border-purple-600/30',
      animation: 'alertPulse'
    }
  ];

  const toggleUsecase = async (usecaseId: string) => {
    if (loading || processingUsecases.has(usecaseId)) {
      console.log(`⏳ Already processing ${usecaseId}, skipping...`);
      return;
    }
    
    setLoading(true);
    setProcessingUsecases(prev => new Set([...prev, usecaseId]));
    
    try {
      const isCurrentlyActive = activeUsecases.has(usecaseId);
      
      if (isCurrentlyActive) {
        // Stop this specific detection
        const usecase = usecases.find(u => u.id === usecaseId);
        setStatusMessage(`Stopping ${usecase?.name || usecaseId}...`);
        await onStopDetection(camera.id, usecaseId);
        
        // Immediately update UI state
        setActiveUsecases(prev => {
          const newSet = new Set(prev);
          newSet.delete(usecaseId);
          return newSet;
        });
        setStatusMessage(`${usecase?.name || usecaseId} stopped successfully`);
      } else {
        // Start this detection
        const usecase = usecases.find(u => u.id === usecaseId);
        setStatusMessage(`Starting ${usecase?.name || usecaseId}...`);
        await onStartDetection(camera.id, usecaseId);
        
        // Immediately update UI state
        setActiveUsecases(prev => new Set([...prev, usecaseId]));
        setStatusMessage(`${usecase?.name || usecaseId} started successfully`);
      }
      
      // Reload active detections from backend to sync state
      setTimeout(() => {
        loadActiveDetections();
      }, 1000);
      
    } catch (error) {
      console.error('Failed to toggle detection:', error);
      const errorMessage = error instanceof Error ? error.message : 'Unknown error';
      setStatusMessage(`Error: ${errorMessage}`);
      
      // Reload to ensure UI is in sync with backend
      setTimeout(() => {
        loadActiveDetections();
      }, 500);
    } finally {
      setLoading(false);
      // Clear processing flag after delay
      setTimeout(() => {
        setProcessingUsecases(prev => {
          const newSet = new Set(prev);
          newSet.delete(usecaseId);
          return newSet;
        });
      }, 2000);
    }
  };

  const stopAllDetections = async () => {
    if (loading) return;
    
    setLoading(true);
    try {
      console.log('🛑 Stopping all detections for camera:', camera.id);
      console.log('🛑 Active usecases to stop:', Array.from(activeUsecases));
      
      if (activeUsecases.size === 0) {
        setStatusMessage('No active detections to stop');
        return;
      }
      
      setStatusMessage('Stopping all detections...');
      
      // Stop all active detections for this camera
      const stopPromises = Array.from(activeUsecases).map(async (usecase) => {
        try {
          console.log(`🛑 Stopping ${usecase} for ${camera.id}`);
          await onStopDetection(camera.id, usecase);
          console.log(`✅ Stopped ${usecase}`);
        } catch (error) {
          console.error(`❌ Failed to stop ${usecase}:`, error);
        }
      });
      
      await Promise.all(stopPromises);
      
      // Clear active usecases immediately
      setActiveUsecases(new Set());
      setStatusMessage('All detections stopped');
      
      // Reload from backend to ensure consistency
      setTimeout(() => {
        loadActiveDetections();
      }, 1000);
      
    } catch (error) {
      console.error('Failed to stop all detections:', error);
      const errorMessage = error instanceof Error ? error.message : 'Unknown error';
      setStatusMessage(`Error stopping detections: ${errorMessage}`);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 bg-black/80 backdrop-blur-sm z-50 flex items-center justify-center p-4">
      <Card className="bg-gray-900 border-gray-800 max-w-2xl w-full max-h-[90vh] overflow-y-auto">
        <CardHeader>
          <div className="flex items-center justify-between">
            <div>
              <CardTitle className="text-white">Select Detection Type</CardTitle>
              <p className="text-gray-400 text-sm mt-1">
                Camera: {camera.name} ({camera.ip_address})
              </p>
            </div>
            <Button variant="ghost" size="sm" onClick={onClose}>
              <X className="h-4 w-4" />
            </Button>
          </div>
        </CardHeader>
        <CardContent className="space-y-4">
          {/* Current Status */}
          <div className="p-3 bg-gray-800 rounded-lg">
            <div className="flex items-center justify-between mb-2">
              <span className="text-gray-400">Detection Status:</span>
              <Badge variant={activeUsecases.size > 0 ? 'default' : 'secondary'} className="flex items-center gap-1">
                {activeUsecases.size > 0 && (
                  <div className="w-2 h-2 bg-green-400 rounded-full animate-pulse"></div>
                )}
                {activeUsecases.size > 0 ? `${activeUsecases.size} ACTIVE` : 'INACTIVE'}
              </Badge>
            </div>
            
            {statusMessage && (
              <div className="mb-2 text-sm text-blue-400">
                {statusMessage}
              </div>
            )}
            
            {activeUsecases.size > 0 && (
              <div className="flex flex-wrap gap-2">
                {Array.from(activeUsecases).map(usecaseId => {
                  const usecase = usecases.find(u => u.id === usecaseId);
                  return (
                    <Badge key={usecaseId} variant="outline" className="text-xs flex items-center gap-1">
                      <div className="w-1.5 h-1.5 bg-green-400 rounded-full animate-pulse"></div>
                      {usecase?.name || usecaseId}
                    </Badge>
                  );
                })}
              </div>
            )}
          </div>

          {/* Use Case Selection */}
          <div className="space-y-3">
            <h4 className="text-white font-medium">Available Detection Types:</h4>
            
            {usecases.map((usecase) => {
              const Icon = usecase.icon;
              const isActive = activeUsecases.has(usecase.id);
              
              return (
                <Card
                  key={usecase.id}
                  className={`transition-all border-2 group ${
                    isActive
                      ? `${usecase.borderColor} ${usecase.bgColor}`
                      : 'border-gray-700 bg-gray-800 hover:border-gray-600'
                  }`}
                >
                  <CardContent className="p-4">
                    <div className="flex items-start gap-3">
                      <div className={`p-2 rounded-lg ${usecase.bgColor} relative overflow-hidden`}>
                        <Icon 
                          className={`h-6 w-6 ${usecase.color} group-hover:animate-${usecase.animation}`} 
                          style={{
                            animation: isActive ? `${usecase.animation} 2s infinite` : 'none'
                          }}
                        />
                      </div>
                      <div className="flex-1">
                        <h5 className="text-white font-medium mb-1">{usecase.name}</h5>
                        <p className="text-gray-400 text-sm">{usecase.description}</p>
                      </div>
                      <div className="flex gap-2">
                        {usecase.requiresSetup && !isActive && (
                          <Button
                            size="sm"
                            variant="outline"
                            onClick={() => {
                              if (usecase.id === 'restricted-area') {
                                setShowRestrictedAreaSetup(true);
                              } else if (usecase.id === 'intrusion-detection') {
                                setShowIntrusionSetup(true);
                              }
                            }}
                            className="min-w-[100px] border-yellow-500 text-yellow-500 hover:bg-yellow-500/10"
                          >
                            <Eye className="w-4 h-4 mr-1" />
                            Setup Zone
                          </Button>
                        )}
                        <Button
                          size="sm"
                          variant={isActive ? "destructive" : "default"}
                          onClick={() => toggleUsecase(usecase.id)}
                          disabled={loading || processingUsecases.has(usecase.id) || (usecase.requiresSetup && !isActive && (usecase.id === 'restricted-area' || (usecase.id === 'intrusion-detection' && !intrusionConfigured[camera.id])))}
                          className="min-w-[80px]"
                        >
                          {(loading || processingUsecases.has(usecase.id)) ? (
                            <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
                          ) : isActive ? (
                            <>
                              <Minus className="w-4 h-4 mr-1" />
                              Stop
                            </>
                          ) : (
                            <>
                              <Plus className="w-4 h-4 mr-1" />
                              {usecase.requiresSetup ? 'Start' : 'Start'}
                            </>
                          )}
                        </Button>
                      </div>
                    </div>
                  </CardContent>
                </Card>
              );
            })}
            
            <div className="text-center text-sm text-gray-400 mt-4 p-2 bg-blue-900/20 rounded">
              💡 Tip: You can run multiple detection types simultaneously on the same camera for comprehensive monitoring
            </div>
          </div>

          {/* Action Buttons */}
          <div className="flex gap-3 pt-4">
            {activeUsecases.size > 0 && (
              <div className="flex gap-2">
                <Button
                  onClick={stopAllDetections}
                  disabled={loading}
                  className="bg-red-600 hover:bg-red-700"
                >
                  <Square className="h-4 w-4 mr-2" />
                  Stop All Detections
                </Button>
                <Button
                  onClick={async () => {
                    try {
                      const token = localStorage.getItem('csense_auth_token');
                      const response = await fetch('/api/detection/force-stop-all', {
                        method: 'POST',
                        headers: { 'Authorization': `Bearer ${token}` }
                      });
                      if (response.ok) {
                        setActiveUsecases(new Set());
                        setStatusMessage('Force stopped all detections');
                        setTimeout(loadActiveDetections, 1000);
                      }
                    } catch (error) {
                      console.error('Force stop failed:', error);
                    }
                  }}
                  disabled={loading}
                  className="bg-red-800 hover:bg-red-900 text-xs"
                >
                  Force Stop
                </Button>
              </div>
            )}
            
            <Button
              variant="outline"
              onClick={() => {
                // Reload detections one more time before closing
                loadActiveDetections();
                onClose();
              }}
              className="border-gray-700 text-gray-300 flex-1"
            >
              Close
            </Button>
          </div>
        </CardContent>
      </Card>
      
      {/* Restricted Area Setup Modal */}
      {showRestrictedAreaSetup && (
        <div className="fixed inset-0 bg-black/90 backdrop-blur-sm z-[60] flex items-center justify-center p-4">
          <Card className="bg-gray-900 border-gray-800 max-w-4xl w-full max-h-[90vh] overflow-y-auto">
            <CardHeader>
              <div className="flex items-center justify-between">
                <div>
                  <CardTitle className="text-white">Setup Restricted Area</CardTitle>
                  <p className="text-gray-400 text-sm mt-1">
                    Draw restricted zones on the camera stream
                  </p>
                </div>
                <Button variant="ghost" size="sm" onClick={() => setShowRestrictedAreaSetup(false)}>
                  <X className="h-4 w-4" />
                </Button>
              </div>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="bg-black rounded-lg overflow-hidden aspect-video relative border border-gray-700">
                {camera.rtsp_url ? (
                  <div className="w-full h-full relative">
                    <img
                      src={`/api/cameras/${camera.id}/live-stream`}
                      alt="Camera Stream"
                      className="w-full h-full object-cover"
                      onError={(e) => {
                        const target = e.target as HTMLImageElement;
                        target.style.display = 'none';
                        const fallback = target.nextElementSibling as HTMLElement;
                        if (fallback) fallback.style.display = 'flex';
                      }}
                    />
                    <div className="w-full h-full hidden items-center justify-center text-white bg-gray-900">
                      <div className="text-center">
                        <AlertTriangle className="w-16 h-16 mx-auto mb-4 text-gray-400" />
                        <p className="text-lg mb-2">Stream Preview</p>
                        <p className="text-sm text-gray-400 mb-4">
                          Click and drag to draw restricted areas
                        </p>
                      </div>
                    </div>
                    
                    {/* Drawing overlay */}
                    <div className="absolute inset-0 pointer-events-auto">
                      <svg className="w-full h-full" style={{ cursor: 'crosshair' }}>
                        {/* Example restricted area */}
                        <rect
                          x="20%"
                          y="30%"
                          width="30%"
                          height="40%"
                          fill="rgba(255, 0, 0, 0.3)"
                          stroke="#ff0000"
                          strokeWidth="2"
                          strokeDasharray="5,5"
                        />
                        <text x="35%" y="52%" fill="white" fontSize="14" textAnchor="middle">
                          Restricted Zone 1
                        </text>
                      </svg>
                    </div>
                  </div>
                ) : (
                  <div className="w-full h-full flex items-center justify-center text-white">
                    <div className="text-center">
                      <AlertTriangle className="w-16 h-16 mx-auto mb-4 text-gray-400" />
                      <p>No stream URL available</p>
                    </div>
                  </div>
                )}
              </div>
              
              <div className="grid grid-cols-2 gap-4">
                <div className="space-y-2">
                  <h4 className="text-white font-medium">Drawing Tools</h4>
                  <div className="flex gap-2">
                    <Button size="sm" variant="outline" className="border-red-500 text-red-500">
                      Rectangle
                    </Button>
                    <Button size="sm" variant="outline" className="border-blue-500 text-blue-500">
                      Polygon
                    </Button>
                    <Button size="sm" variant="outline" className="border-gray-500 text-gray-400">
                      Clear All
                    </Button>
                  </div>
                </div>
                <div className="space-y-2">
                  <h4 className="text-white font-medium">Zone Settings</h4>
                  <div className="text-sm text-gray-400">
                    <p>• Click and drag to create zones</p>
                    <p>• Right-click to delete zones</p>
                    <p>• Zones will trigger alerts when breached</p>
                  </div>
                </div>
              </div>
              
              <div className="flex gap-3 pt-4">
                <Button
                  onClick={() => {
                    // Save restricted area configuration
                    setShowRestrictedAreaSetup(false);
                    // Enable the restricted area detection
                    toggleUsecase('restricted-area');
                  }}
                  className="bg-green-600 hover:bg-green-700"
                >
                  <Check className="h-4 w-4 mr-2" />
                  Save & Enable Detection
                </Button>
                <Button
                  variant="outline"
                  onClick={() => setShowRestrictedAreaSetup(false)}
                  className="border-gray-700 text-gray-300"
                >
                  Cancel
                </Button>
              </div>
            </CardContent>
          </Card>
        </div>
      )}
      
      {/* Intrusion Detection Setup Modal */}
      {showIntrusionSetup && (
        <IntrusionDetectionSetup
          camera={camera}
          onClose={() => setShowIntrusionSetup(false)}
          onSave={async (config) => {
            try {
              const token = localStorage.getItem('csense_auth_token');
              const response = await fetch(`/api/detection/intrusion/configure/${camera.id}`, {
                method: 'POST',
                headers: {
                  'Authorization': `Bearer ${token}`,
                  'Content-Type': 'application/json'
                },
                body: JSON.stringify(config)
              });
              
              if (response.ok) {
                setStatusMessage('Intrusion detection configured successfully');
                // Mark as configured
                setIntrusionConfigured(prev => ({
                  ...prev,
                  [camera.id]: true
                }));
                // Enable the intrusion detection
                await toggleUsecase('intrusion-detection');
              } else {
                throw new Error('Failed to configure intrusion detection');
              }
            } catch (error) {
              console.error('Failed to configure intrusion detection:', error);
              setStatusMessage('Failed to configure intrusion detection');
            }
          }}
        />
      )}
    </div>
  );
}