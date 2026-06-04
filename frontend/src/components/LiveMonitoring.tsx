import React, { useState, useEffect, useRef } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from './ui/card';
import { Button } from './ui/button';
import { Badge } from './ui/badge';
import { 
  Camera, Settings, AlertTriangle, Play, Square, RotateCcw,
  Activity, Shield, Car, Flame, Monitor, RefreshCw, Plus,
  Maximize2, Volume2, Info, CheckCircle2, Zap, LayoutGrid,
  ChevronRight, Circle, Layers, Radio, Crosshair
} from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import { AlertDisplay } from './AlertDisplay';
import { AlertsPage } from './AlertsPage';

// --- Shared Glass Components ---

const GlassPanel: React.FC<{ children: React.ReactNode; className?: string; title?: string; icon?: any; headerAction?: React.ReactNode }> = ({ children, className = '', title, icon: Icon, headerAction }) => (
  <div className={`bg-white/5 backdrop-blur-2xl border border-white/10 rounded-2xl overflow-hidden shadow-2xl ${className}`}>
    {(title || Icon || headerAction) && (
      <div className="px-6 py-4 border-b border-white/5 flex items-center justify-between bg-white/[0.02]">
        <div className="flex items-center gap-3">
          {Icon && <Icon className="w-4 h-4 text-blue-400" />}
          {title && <h3 className="text-[10px] font-black tracking-[0.2em] text-white uppercase">{title}</h3>}
        </div>
        {headerAction}
      </div>
    )}
    <div className="p-6">
      {children}
    </div>
  </div>
);

// --- Sub-Components ---

interface Camera {
  id: string;
  name: string;
  streamUrl: string;
  detectionType: string;
  enabled: boolean;
}

const VideoStream = ({ camera, isActive }: { camera: Camera; isActive: boolean }) => {
  const videoRef = useRef<HTMLVideoElement>(null);
  const imgRef = useRef<HTMLImageElement>(null);
  const [streamType, setStreamType] = useState<'video' | 'mjpeg' | 'error'>('video');
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    if (!isActive) return;
    const video = videoRef.current;
    if (video) {
      video.src = camera.streamUrl;
      video.load();
      const handleLoadStart = () => setIsLoading(true);
      const handleCanPlay = () => { setIsLoading(false); setStreamType('video'); };
      const handleError = () => { setStreamType('mjpeg'); setIsLoading(false); };
      video.addEventListener('loadstart', handleLoadStart);
      video.addEventListener('canplay', handleCanPlay);
      video.addEventListener('error', handleError);
      return () => {
        video.removeEventListener('loadstart', handleLoadStart);
        video.removeEventListener('canplay', handleCanPlay);
        video.removeEventListener('error', handleError);
      };
    }
  }, [camera.streamUrl, isActive]);

  useEffect(() => {
    if (streamType === 'mjpeg' && imgRef.current) {
      const img = imgRef.current;
      img.src = camera.streamUrl;
      const handleLoad = () => setIsLoading(false);
      const handleError = () => { setStreamType('error'); setIsLoading(false); };
      img.addEventListener('load', handleLoad);
      img.addEventListener('error', handleError);
      return () => {
        img.removeEventListener('load', handleLoad);
        img.removeEventListener('error', handleError);
      };
    }
  }, [streamType, camera.streamUrl]);

  return (
    <div className="relative w-full h-full bg-black/40 rounded-xl overflow-hidden group">
      {isLoading && (
        <div className="absolute inset-0 flex flex-col items-center justify-center bg-[#0a0b14] z-10">
           <div className="relative w-12 h-12">
              <div className="absolute inset-0 border-2 border-blue-500/20 rounded-full" />
              <div className="absolute inset-0 border-2 border-blue-500 border-t-transparent rounded-full animate-spin" />
           </div>
           <p className="mt-4 text-[10px] font-black uppercase tracking-widest text-blue-100/20 animate-pulse">Establishing Link...</p>
        </div>
      )}

      {streamType === 'video' && (
        <video ref={videoRef} className="w-full h-full object-cover grayscale-[0.2] transition-all hover:grayscale-0" autoPlay muted playsInline controls={false} />
      )}

      {streamType === 'mjpeg' && (
        <img ref={imgRef} className="w-full h-full object-cover grayscale-[0.2] transition-all hover:grayscale-0" alt="Live Stream" />
      )}

      {streamType === 'error' && !isLoading && (
        <div className="absolute inset-0 flex flex-col items-center justify-center bg-red-950/20 backdrop-blur-md">
           <AlertTriangle className="w-10 h-10 text-red-500/40 mb-4" />
           <p className="text-[10px] font-black text-red-400 uppercase tracking-widest">Signal Interrupted</p>
           <p className="text-[8px] text-red-100/20 mt-1 font-mono uppercase">Node Timeout // {camera.id}</p>
        </div>
      )}

      {/* Internal HUD */}
      {!isLoading && streamType !== 'error' && (
        <>
          <div className="absolute top-4 left-4 flex gap-2">
             <div className="flex items-center gap-2 px-2 py-1 bg-red-600/20 backdrop-blur-md border border-red-500/30 rounded-lg">
                <div className="w-2 h-2 rounded-full bg-red-500 animate-pulse shadow-[0_0_8px_rgba(239,68,68,0.5)]" />
                <span className="text-[9px] font-bold text-white uppercase tracking-widest">Live Recon</span>
             </div>
             <div className="flex items-center gap-2 px-2 py-1 bg-white/5 backdrop-blur-md border border-white/10 rounded-lg">
                <Activity className="w-3 h-3 text-emerald-400" />
                <span className="text-[9px] font-bold text-white uppercase tracking-widest">AI ACTIVE</span>
             </div>
          </div>
          <div className="absolute bottom-4 left-4 right-4 flex items-end justify-between">
             <div className="flex flex-col">
                <span className="text-[10px] font-black text-white uppercase tracking-widest drop-shadow-lg">{camera.name}</span>
                <span className="text-[8px] font-bold text-blue-400/60 uppercase tracking-tighter">{camera.detectionType} node</span>
             </div>
             <div className="flex gap-2 opacity-0 group-hover:opacity-100 transition-opacity">
                <Button size="icon" variant="ghost" className="w-8 h-8 rounded-lg bg-black/40 hover:bg-white/10 text-white backdrop-blur-md">
                   <Maximize2 className="w-3.5 h-3.5" />
                </Button>
             </div>
          </div>
        </>
      )}
    </div>
  );
};

// --- Main Component ---

export function LiveMonitoring({ setupData, onBackToSetup }: any) {
  const [cameras] = useState<Camera[]>(setupData?.cameras || []);
  const [detectionStates, setDetectionStates] = useState<{[key: string]: boolean}>({});
  const [recordingStates, setRecordingStates] = useState<{[key: string]: boolean}>({});
  const [showAlertsPage, setShowAlertsPage] = useState(false);
  const [viewMode, setViewMode] = useState<'grid' | 'solo'>('grid');

  useEffect(() => {
    const initialStates: {[key: string]: boolean} = {};
    cameras.forEach(camera => { initialStates[camera.id] = false; });
    setDetectionStates(initialStates);
  }, [cameras]);

  const toggleDetection = (id: string) => {
    setDetectionStates(prev => ({ ...prev, [id]: !prev[id] }));
  };

  const enabledCameras = cameras.filter(cam => cam.enabled);

  if (showAlertsPage) return <AlertsPage onBack={() => setShowAlertsPage(false)} />;

  return (
    <div className="min-h-screen bg-[#0a0b14] text-white p-6 pb-32 space-y-8">
      {/* Neural Background */}
      <div className="fixed inset-0 pointer-events-none z-0">
        <div className="absolute top-0 right-0 w-[800px] h-[800px] bg-blue-600/[0.03] blur-[150px]" />
        <div className="absolute inset-0 bg-[url('https://grainy-gradients.vercel.app/noise.svg')] opacity-[0.02] mix-blend-overlay" />
      </div>

      <div className="relative z-10 flex flex-col gap-8 h-full">
        {/* Header Triage */}
        <div className="flex flex-wrap items-center justify-between gap-6">
           <div className="flex items-center gap-6">
              <div className="w-14 h-14 rounded-2xl bg-blue-600/10 border border-blue-500/20 flex items-center justify-center shadow-2xl">
                 <Radio className="w-7 h-7 text-blue-400 animate-pulse" />
              </div>
              <div>
                 <h1 className="text-3xl font-black tracking-tighter uppercase text-white">Live Recon Grid</h1>
                 <p className="text-sm font-medium text-blue-100/40 mt-1 uppercase tracking-widest">
                    Synchronizing {enabledCameras.length} Neural Nodes Protocol 4.2.1
                 </p>
              </div>
           </div>
           
           <div className="flex items-center gap-3 bg-white/5 border border-white/10 rounded-3xl p-1.5 backdrop-blur-xl shadow-2xl">
              <button 
                 onClick={() => setViewMode('grid')}
                 className={`flex items-center gap-2 px-6 py-2.5 rounded-2xl font-black text-[10px] uppercase tracking-widest transition-all ${viewMode === 'grid' ? 'bg-blue-600 text-white shadow-lg shadow-blue-600/20' : 'text-blue-100/40 hover:text-white'}`}
              >
                 <LayoutGrid className="w-3.5 h-3.5" /> Matrix
              </button>
              <button 
                 onClick={() => setViewMode('solo')}
                 className={`flex items-center gap-2 px-6 py-2.5 rounded-2xl font-black text-[10px] uppercase tracking-widest transition-all ${viewMode === 'solo' ? 'bg-blue-600 text-white shadow-lg shadow-blue-600/20' : 'text-blue-100/40 hover:text-white'}`}
              >
                 <Crosshair className="w-3.5 h-3.5" /> Focal
              </button>
           </div>
        </div>

        <div className="grid grid-cols-1 xl:grid-cols-4 gap-8 flex-1">
          {/* Main Visual Arena */}
          <div className="xl:col-span-3 space-y-6">
             {enabledCameras.length === 0 ? (
                <div className="h-[60vh] flex flex-col items-center justify-center rounded-[40px] border-2 border-dashed border-white/5 bg-white/[0.01]">
                   <Camera className="w-20 h-20 text-blue-500/10 mb-6" />
                   <h3 className="text-xl font-black uppercase text-blue-100/20 tracking-tighter">No Neural Links Established</h3>
                   <Button onClick={onBackToSetup} className="mt-8 bg-blue-600/20 border border-blue-500/20 text-blue-400 hover:bg-blue-600 hover:text-white font-black px-10 py-6 rounded-2xl transition-all">
                      Configure Nodes
                   </Button>
                </div>
             ) : (
                <div className={`grid gap-6 ${viewMode === 'grid' ? 'grid-cols-1 lg:grid-cols-2' : 'grid-cols-1'}`}>
                   {enabledCameras.map((camera) => (
                      <GlassPanel key={camera.id} className="p-4 border-white/10 hover:border-blue-500/30 transition-all duration-500 h-full flex flex-col">
                         <div className="flex-1 aspect-video mb-4 min-h-[300px]">
                            <VideoStream camera={camera} isActive={true} />
                         </div>
                         <div className="flex flex-col sm:flex-row items-center justify-between gap-4 pt-2">
                            <div className="flex items-center gap-3">
                               <div className={`w-3 h-3 rounded-full ${detectionStates[camera.id] ? 'bg-emerald-500 shadow-[0_0_10px_#10b981]' : 'bg-white/10'}`} />
                               <div>
                                  <p className="text-xs font-black uppercase tracking-tight text-white">{camera.name}</p>
                                  <p className="text-[9px] font-bold text-blue-100/40 uppercase tracking-widest">{camera.detectionType}</p>
                               </div>
                            </div>
                            <div className="flex gap-2 w-full sm:w-auto">
                               <Button 
                                  onClick={() => toggleDetection(camera.id)}
                                  className={`flex-1 sm:flex-none font-black text-[10px] uppercase px-6 py-5 rounded-xl transition-all ${detectionStates[camera.id] ? 'bg-red-600/20 border border-red-500/20 text-red-500 hover:bg-red-600 hover:text-white' : 'bg-blue-600/20 border border-blue-500/20 text-blue-400 hover:bg-blue-600 hover:text-white'}`}
                               >
                                  {detectionStates[camera.id] ? <><Square className="w-3 h-3 mr-2" /> DISENGAGE</> : <><Play className="w-3 h-3 mr-2" /> ENGAGE AI</>}
                               </Button>
                               <Button 
                                  variant="ghost" 
                                  size="icon" 
                                  onClick={() => setRecordingStates(prev => ({...prev, [camera.id]: !prev[camera.id]}))}
                                  className={`w-12 h-12 rounded-xl transition-all ${recordingStates[camera.id] ? 'bg-red-600 text-white shadow-lg' : 'bg-white/5 text-blue-100/20 hover:text-white hover:bg-white/10'}`}
                               >
                                  <div className={`w-3 h-3 rounded-full ${recordingStates[camera.id] ? 'bg-white animate-pulse' : 'bg-current'}`} />
                               </Button>
                            </div>
                         </div>
                      </GlassPanel>
                   ))}
                </div>
             )}
          </div>

          {/* Tactical Sidebar */}
          <div className="space-y-8">
             <GlassPanel title="Protocol Health" icon={Shield}>
                 <div className="space-y-4">
                    {[
                      { l: 'Encryption', v: 'AES-4096', p: 100, c: 'bg-blue-500' },
                      { l: 'Link Signal', v: '98%', p: 98, c: 'bg-emerald-500' },
                      { l: 'Node Latency', v: '12ms', p: 85, c: 'bg-blue-400' }
                    ].map((s, idx) => (
                       <div key={idx} className="space-y-2">
                          <div className="flex justify-between text-[8px] font-black uppercase tracking-widest">
                             <span className="text-blue-100/40">{s.l} // {s.v}</span>
                             <span className="text-white">{s.p}%</span>
                          </div>
                          <div className="w-full h-1 bg-white/5 rounded-full overflow-hidden">
                             <div className={`h-full ${s.c} shadow-[0_0_8px_rgba(0,0,0,0.5)]`} style={{ width: `${s.p}%` }} />
                          </div>
                       </div>
                    ))}
                 </div>
             </GlassPanel>

             <GlassPanel title="Recent Intel Stream" icon={Zap} className="flex-1 min-h-[400px] flex flex-col">
                <div className="flex-1 overflow-auto no-scrollbar py-2">
                   <AlertDisplay onViewAll={() => setShowAlertsPage(true)} isCompact />
                </div>
                <Button className="w-full mt-4 bg-white/5 hover:bg-white/10 text-white font-black text-[10px] uppercase py-4 rounded-xl border border-white/5 transition-all">
                   Full Intelligence Log
                </Button>
             </GlassPanel>

             <GlassPanel className="bg-blue-600/10 border-blue-500/20">
                <div className="flex items-start gap-4">
                   <div className="w-10 h-10 rounded-xl bg-blue-600/20 flex items-center justify-center flex-shrink-0">
                      <Info className="w-5 h-5 text-blue-400" />
                   </div>
                   <div>
                      <p className="text-[10px] font-black text-white uppercase tracking-widest mb-1">Grid Insight</p>
                      <p className="text-[9px] text-blue-100/40 leading-relaxed font-light italic">
                         Neural engine is currently optimizing node dispersion for Sector Gamma. Coverage integrity at 99.4%.
                      </p>
                   </div>
                </div>
             </GlassPanel>
          </div>
        </div>
      </div>
    </div>
  );
}
