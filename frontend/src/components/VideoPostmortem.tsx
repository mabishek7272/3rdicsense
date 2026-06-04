import React, { useState, useRef } from 'react';
import { motion } from 'framer-motion';
import { Upload, Play, AlertTriangle, Clock, ServerCrash } from 'lucide-react';
import { Button } from './ui/button';

export function VideoPostmortem() {
  const [file, setFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [analyzing, setAnalyzing] = useState(false);
  const [results, setResults] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);
  const videoRef = useRef<HTMLVideoElement>(null);

  const [brightness, setBrightness] = useState(100);
  const [contrast, setContrast] = useState(100);
  const [saturation, setSaturation] = useState(100);

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      const selectedFile = e.target.files[0];
      setFile(selectedFile);
      setPreviewUrl(URL.createObjectURL(selectedFile));
      setResults(null);
      setError(null);
    }
  };

  const startAnalysis = async () => {
    if (!file) return;

    setAnalyzing(true);
    setError(null);

    const formData = new FormData();
    formData.append('file', file);

    try {
      // Connect to the demo backend running on localhost:5000
      const response = await fetch('http://localhost:5000/api/analyze-video', {
        method: 'POST',
        body: formData,
      });

      if (!response.ok) {
        throw new Error(`Analysis failed with status: ${response.status}`);
      }

      const data = await response.json();
      if (data.success) {
        setResults(data);
        if (data.output_video) {
          // Replace preview with the processed video
          setPreviewUrl(`http://localhost:5000/api/download-analyzed-video/${data.output_video}`);
        }
      } else {
        setError(data.message || 'Analysis failed');
      }
    } catch (err: any) {
      setError(err.message || 'Failed to connect to analysis server. Ensure it is running on port 5000.');
    } finally {
      setAnalyzing(false);
    }
  };

  const seekToAlert = (timeOffset: number) => {
    if (videoRef.current) {
      videoRef.current.currentTime = timeOffset;
      videoRef.current.play();
    }
  };

  const formatTime = (seconds: number) => {
    const mins = Math.floor(seconds / 60);
    const secs = Math.floor(seconds % 60);
    return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
  };

  return (
    <div className="p-6 h-full flex flex-col">
      <div className="mb-6 flex justify-between items-end">
        <div>
          <h1 className="text-2xl font-black uppercase tracking-tight text-white mb-2">Forensic Analysis Lab</h1>
          <p className="text-sm text-blue-100/40">Offline video postmortem & suspect detection</p>
        </div>
      </div>

      <div className="flex-1 grid grid-cols-1 lg:grid-cols-3 gap-6 min-h-0">
        
        {/* Main Video Area */}
        <div className="lg:col-span-2 flex flex-col gap-6 overflow-hidden">
          {!previewUrl ? (
            <div 
              className="flex-1 border-2 border-dashed border-white/10 rounded-2xl bg-white/5 flex flex-col items-center justify-center cursor-pointer hover:bg-white/10 transition-colors"
              onClick={() => document.getElementById('videoInput')?.click()}
            >
              <input 
                type="file" 
                id="videoInput" 
                accept="video/*" 
                className="hidden" 
                onChange={handleFileSelect} 
              />
              <div className="w-20 h-20 bg-blue-500/20 rounded-full flex items-center justify-center mb-4">
                <Upload className="w-10 h-10 text-blue-400" />
              </div>
              <h3 className="text-lg font-bold text-white mb-2">Upload Recorded Footage</h3>
              <p className="text-sm text-white/40">Support MP4, AVI, MKV up to 500MB</p>
              <Button className="mt-6 bg-blue-600 hover:bg-blue-700 text-white">Browse Files</Button>
            </div>
          ) : (
            <div className="flex-1 bg-black rounded-2xl overflow-hidden border border-white/10 relative shadow-2xl flex items-center justify-center">
              <video 
                ref={videoRef}
                src={previewUrl} 
                controls 
                className="w-full max-h-[70vh] object-contain"
                style={{ filter: `brightness(${brightness}%) contrast(${contrast}%) saturate(${saturation}%)` }} 
              />
            </div>
          )}
        </div>

        {/* Sidebar Controls & Results */}
        <div className="flex flex-col gap-6 overflow-y-auto pr-2 custom-scrollbar">
          {previewUrl && !results && (
            <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} className="bg-white/5 border border-white/5 rounded-2xl p-6">
              <h3 className="text-sm font-bold text-white mb-4 uppercase tracking-wider flex items-center gap-2">
                <Play className="w-4 h-4 text-blue-400" /> Analysis Controls
              </h3>
              
              <div className="space-y-4 mb-6">
                <div>
                  <div className="flex justify-between text-xs text-white/40 mb-2">
                    <label>Brightness</label>
                    <span className="text-blue-400 font-mono">{brightness}%</span>
                  </div>
                  <input type="range" min="0" max="200" value={brightness} onChange={(e) => setBrightness(Number(e.target.value))} className="w-full accent-blue-500" />
                </div>
                
                <div>
                  <div className="flex justify-between text-xs text-white/40 mb-2">
                    <label>Contrast</label>
                    <span className="text-blue-400 font-mono">{contrast}%</span>
                  </div>
                  <input type="range" min="0" max="200" value={contrast} onChange={(e) => setContrast(Number(e.target.value))} className="w-full accent-blue-500" />
                </div>
                
                <div>
                  <div className="flex justify-between text-xs text-white/40 mb-2">
                    <label>Saturation</label>
                    <span className="text-blue-400 font-mono">{saturation}%</span>
                  </div>
                  <input type="range" min="0" max="200" value={saturation} onChange={(e) => setSaturation(Number(e.target.value))} className="w-full accent-blue-500" />
                </div>
              </div>

              <Button 
                onClick={startAnalysis} 
                disabled={analyzing}
                className="w-full bg-blue-600 hover:bg-blue-700 text-white font-bold h-12"
              >
                {analyzing ? (
                  <div className="flex items-center gap-2">
                    <div className="w-4 h-4 border-2 border-white/20 border-t-white rounded-full animate-spin" />
                    Processing with AI...
                  </div>
                ) : (
                  <div className="flex items-center gap-2">
                    <Play className="w-4 h-4" /> Start Processing
                  </div>
                )}
              </Button>
            </motion.div>
          )}

          {error && (
            <motion.div initial={{ opacity: 0, scale: 0.95 }} animate={{ opacity: 1, scale: 1 }} className="bg-red-500/10 border border-red-500/20 p-4 rounded-xl flex gap-3 text-red-400">
              <ServerCrash className="w-5 h-5 flex-shrink-0" />
              <p className="text-sm font-medium leading-snug">{error}</p>
            </motion.div>
          )}

          {results && (
            <motion.div initial={{ opacity: 0, x: 20 }} animate={{ opacity: 1, x: 0 }} className="bg-white/5 border border-white/5 rounded-2xl p-6 flex-1 flex flex-col min-h-0">
              <h3 className="text-sm font-bold text-white mb-4 uppercase tracking-wider flex items-center justify-between">
                <span>Detection Results</span>
                <span className="px-2 py-1 bg-blue-500/20 text-blue-400 rounded-md text-xs">
                  {results.alerts?.length || 0} Suspects
                </span>
              </h3>
              
              <div className="flex-1 overflow-y-auto space-y-3 pr-2 custom-scrollbar">
                {results.alerts?.length === 0 ? (
                  <div className="text-center py-8">
                    <div className="w-12 h-12 rounded-full bg-white/5 flex items-center justify-center mx-auto mb-3">
                      <AlertTriangle className="w-6 h-6 text-white/20" />
                    </div>
                    <p className="text-sm text-white/40">No suspects detected in this footage.</p>
                  </div>
                ) : (
                  results.alerts?.map((alert: any, idx: number) => {
                    const confidence = Math.round((alert.confidence || 0) * 100);
                    const isHighRisk = confidence >= 90;
                    
                    return (
                      <div 
                        key={idx} 
                        onClick={() => seekToAlert(alert.time_offset)}
                        className={`p-4 rounded-xl cursor-pointer border transition-all flex gap-4 items-center group
                          ${isHighRisk 
                            ? 'bg-red-500/5 border-red-500/20 hover:bg-red-500/10' 
                            : 'bg-orange-500/5 border-orange-500/20 hover:bg-orange-500/10'}`}
                      >
                        <div className={`w-10 h-10 rounded-lg flex items-center justify-center flex-shrink-0
                          ${isHighRisk ? 'bg-red-500/20 text-red-400' : 'bg-orange-500/20 text-orange-400'}`}>
                          <AlertTriangle className="w-5 h-5 group-hover:scale-110 transition-transform" />
                        </div>
                        <div className="flex-1 min-w-0">
                          <p className="text-sm font-bold text-white truncate">{alert.suspect || 'Unknown Target'}</p>
                          <div className="flex items-center gap-3 mt-1 text-xs text-white/50">
                            <span className="flex items-center gap-1"><Clock className="w-3 h-3" /> {formatTime(alert.time_offset)}</span>
                            <span className={isHighRisk ? 'text-red-400 font-mono' : 'text-orange-400 font-mono'}>{confidence}% Match</span>
                          </div>
                        </div>
                      </div>
                    );
                  })
                )}
              </div>
            </motion.div>
          )}
        </div>
      </div>
      
      <style>{`
        .custom-scrollbar::-webkit-scrollbar { width: 6px; }
        .custom-scrollbar::-webkit-scrollbar-track { background: transparent; }
        .custom-scrollbar::-webkit-scrollbar-thumb { background: rgba(255,255,255,0.1); border-radius: 10px; }
        .custom-scrollbar::-webkit-scrollbar-thumb:hover { background: rgba(255,255,255,0.2); }
      `}</style>
    </div>
  );
}
