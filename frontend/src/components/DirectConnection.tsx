import React, { useState, useEffect } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Badge } from '@/components/ui/badge';
import { Alert, AlertDescription } from '@/components/ui/alert';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Camera, Wifi, WifiOff, Search, Plus, Monitor, BookOpen, Settings, Play, Square } from 'lucide-react';

interface DirectCamera {
  device_id: string;
  current_ip: string;
  ddns_url: string;
  port: number;
  status: 'online' | 'offline' | 'discovering';
  brand: string;
  model: string;
  stream_url?: string;
  assigned_usecases: string[];
  detection_active: boolean;
}

const DirectConnection: React.FC = () => {
  const [activeTab, setActiveTab] = useState('setup-docs');
  const [cameras, setCameras] = useState<DirectCamera[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  
  const [newCamera, setNewCamera] = useState({
    device_id: '',
    username: 'admin',
    password: '',
    ddns_url: '',
    port: 8080
  });

  const API_BASE = process.env.REACT_APP_API_URL || 'https://csense.airivu.in';

  const getAuthHeaders = () => {
    const token = localStorage.getItem('token');
    return {
      'Authorization': `Bearer ${token}`,
      'Content-Type': 'application/json'
    };
  };

  const fetchCameras = async () => {
    try {
      const response = await fetch(`${API_BASE}/api/direct-cameras`, {
        headers: getAuthHeaders()
      });
      
      if (response.ok) {
        const data = await response.json();
        setCameras(data.cameras || []);
      }
    } catch (err) {
      console.error('Failed to fetch cameras:', err);
    }
  };

  const addCamera = async () => {
    if (!newCamera.device_id || !newCamera.password || !newCamera.ddns_url) {
      setError('Device ID, password, and DDNS URL are required');
      return;
    }

    setLoading(true);
    setError(null);

    try {
      const response = await fetch(`${API_BASE}/api/direct-cameras/add`, {
        method: 'POST',
        headers: getAuthHeaders(),
        body: JSON.stringify(newCamera)
      });

      const data = await response.json();

      if (response.ok) {
        await fetchCameras();
        setNewCamera({
          device_id: '',
          username: 'admin',
          password: '',
          ddns_url: '',
          port: 8080
        });
        setActiveTab('connected-cameras');
      } else {
        setError(data.detail || 'Failed to add camera');
      }
    } catch (err) {
      setError('Network error occurred');
    } finally {
      setLoading(false);
    }
  };

  const assignUsecase = async (cameraId: string, usecase: string, active: boolean) => {
    try {
      const response = await fetch(`${API_BASE}/api/direct-cameras/assign-detection`, {
        method: 'POST',
        headers: getAuthHeaders(),
        body: JSON.stringify({
          camera_id: cameraId,
          usecase: usecase,
          active: active
        })
      });

      if (response.ok) {
        await fetchCameras();
      }
    } catch (err) {
      setError('Failed to assign detection');
    }
  };

  useEffect(() => {
    if (activeTab === 'connected-cameras') {
      fetchCameras();
    }
  }, [activeTab]);

  const SetupDocumentation = () => (
    <div className="space-y-6">
      <div className="text-center mb-8">
        <h2 className="text-3xl font-bold mb-4 text-white">Direct Camera Connection Setup</h2>
        <p className="text-gray-400">Connect your Hikvision cameras directly to C.SENSE without installing any software</p>
      </div>

      <Card className="bg-gray-800 border-gray-700">
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-white">
            <BookOpen className="w-5 h-5" />
            Step 1: Setup Dynamic DNS (2 minutes)
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="bg-blue-900/30 p-4 rounded-lg border border-blue-700/50">
            <h4 className="font-semibold mb-2 text-white">Go to DuckDNS.org:</h4>
            <ol className="list-decimal list-inside space-y-2 text-gray-300">
              <li>Create free account at <a href="https://duckdns.org" target="_blank" className="text-blue-400 underline hover:text-blue-300">duckdns.org</a></li>
              <li>Add subdomain: <code className="bg-gray-700 text-green-400 px-2 py-1 rounded">mycamera.duckdns.org</code></li>
              <li>Copy your token: <code className="bg-gray-700 text-yellow-400 px-2 py-1 rounded">abc123def456</code></li>
            </ol>
          </div>
        </CardContent>
      </Card>

      <Card className="bg-gray-800 border-gray-700">
        <CardHeader>
          <CardTitle className="text-white">Step 2: Router DDNS Configuration</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="bg-green-900/30 p-4 rounded-lg border border-green-700/50">
            <h4 className="font-semibold mb-2 text-white">Router Settings:</h4>
            <ol className="list-decimal list-inside space-y-2 text-gray-300">
              <li>Login to your router (usually 192.168.1.1)</li>
              <li>Find "Dynamic DNS" or "DDNS" section</li>
              <li>Provider: <strong className="text-white">DuckDNS</strong></li>
              <li>Hostname: <code className="bg-gray-700 text-green-400 px-2 py-1 rounded">mycamera.duckdns.org</code></li>
              <li>Token: <code className="bg-gray-700 text-yellow-400 px-2 py-1 rounded">your-token-here</code></li>
              <li>Enable auto-update</li>
            </ol>
          </div>
        </CardContent>
      </Card>

      <Card className="bg-gray-800 border-gray-700">
        <CardHeader>
          <CardTitle className="text-white">Step 3: Port Forwarding Setup</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="bg-yellow-900/30 p-4 rounded-lg border border-yellow-700/50">
            <h4 className="font-semibold mb-2 text-white">Add Port Forwarding Rules:</h4>
            <div className="space-y-2">
              <div className="flex justify-between items-center p-3 bg-gray-700 rounded border border-gray-600">
                <span className="text-gray-300">External Port: <strong className="text-white">8080</strong></span>
                <span className="text-blue-400">→</span>
                <span className="text-gray-300">Internal IP: <strong className="text-white">192.168.1.3</strong>, Port: <strong className="text-white">80</strong></span>
              </div>
              <div className="flex justify-between items-center p-3 bg-gray-700 rounded border border-gray-600">
                <span className="text-gray-300">External Port: <strong className="text-white">8554</strong></span>
                <span className="text-blue-400">→</span>
                <span className="text-gray-300">Internal IP: <strong className="text-white">192.168.1.3</strong>, Port: <strong className="text-white">554</strong></span>
              </div>
            </div>
            <p className="text-sm text-gray-400 mt-2">
              Replace 192.168.1.3 with your camera's actual IP address
            </p>
          </div>
        </CardContent>
      </Card>

      <Card className="bg-gray-800 border-gray-700">
        <CardHeader>
          <CardTitle className="text-white">Step 4: Test Connection</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="bg-purple-900/30 p-4 rounded-lg border border-purple-700/50">
            <h4 className="font-semibold mb-2 text-white">Verify Setup:</h4>
            <ol className="list-decimal list-inside space-y-2 text-gray-300">
              <li>Open browser and go to: <code className="bg-gray-700 text-blue-400 px-2 py-1 rounded">http://mycamera.duckdns.org:8080</code></li>
              <li>You should see Hikvision login page</li>
              <li>Login with your camera credentials</li>
              <li>If successful, proceed to "Add Camera" tab</li>
            </ol>
          </div>
        </CardContent>
      </Card>

      <Alert className="bg-green-900/30 border-green-700/50">
        <AlertDescription className="text-gray-300">
          <strong className="text-green-400">Important:</strong> This setup will NOT interfere with your existing Hik-Connect app or web access. 
          All services can run simultaneously without conflicts.
        </AlertDescription>
      </Alert>

      <div className="text-center">
        <Button onClick={() => setActiveTab('add-camera')} size="lg">
          Setup Complete - Add Camera
        </Button>
      </div>
    </div>
  );

  return (
    <div className="p-6 space-y-6">
      <div className="flex justify-between items-center">
        <h2 className="text-2xl font-bold text-white">Direct Camera Connection</h2>
        <Badge variant="outline" className="text-green-400 border-green-400">No Software Required</Badge>
      </div>

        {error && (
          <Alert variant="destructive" className="bg-red-900/30 border-red-700/50">
            <AlertDescription className="text-red-300">{error}</AlertDescription>
          </Alert>
        )}

        <Tabs value={activeTab} onValueChange={setActiveTab} className="w-full">
          <TabsList className="grid w-full grid-cols-3 bg-gray-800 border-gray-700">
            <TabsTrigger value="setup-docs" className="data-[state=active]:bg-blue-600 data-[state=active]:text-white text-gray-300">Setup Documentation</TabsTrigger>
            <TabsTrigger value="add-camera" className="data-[state=active]:bg-blue-600 data-[state=active]:text-white text-gray-300">Add Camera</TabsTrigger>
            <TabsTrigger value="connected-cameras" className="data-[state=active]:bg-blue-600 data-[state=active]:text-white text-gray-300">Connected Cameras</TabsTrigger>
            </TabsList>

          <TabsContent value="setup-docs">
            <SetupDocumentation />
          </TabsContent>

          <TabsContent value="add-camera">
            <Card className="bg-gray-800 border-gray-700">
              <CardHeader>
                <CardTitle className="flex items-center gap-2 text-white">
                  <Plus className="w-5 h-5" />
                  Add Direct Connection Camera
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <Label htmlFor="device_id" className="text-white">Camera Name</Label>
                    <Input
                      id="device_id"
                      value={newCamera.device_id}
                      onChange={(e) => setNewCamera(prev => ({ ...prev, device_id: e.target.value }))}
                      placeholder="Living Room Camera"
                      className="bg-gray-700 border-gray-600 text-white"
                    />
                  </div>
                  <div>
                    <Label htmlFor="ddns_url" className="text-white">DDNS URL</Label>
                    <Input
                      id="ddns_url"
                      value={newCamera.ddns_url}
                      onChange={(e) => setNewCamera(prev => ({ ...prev, ddns_url: e.target.value }))}
                      placeholder="mycamera.duckdns.org"
                      className="bg-gray-700 border-gray-600 text-white"
                    />
                  </div>
                  <div>
                    <Label htmlFor="username" className="text-white">Username</Label>
                    <Input
                      id="username"
                      value={newCamera.username}
                      onChange={(e) => setNewCamera(prev => ({ ...prev, username: e.target.value }))}
                      className="bg-gray-700 border-gray-600 text-white"
                    />
                  </div>
                  <div>
                    <Label htmlFor="password" className="text-white">Password</Label>
                    <Input
                      id="password"
                      type="password"
                      value={newCamera.password}
                      onChange={(e) => setNewCamera(prev => ({ ...prev, password: e.target.value }))}
                      className="bg-gray-700 border-gray-600 text-white"
                    />
                  </div>
                </div>
                <div className="w-32">
                  <Label htmlFor="port" className="text-white">Port</Label>
                  <Input
                    id="port"
                    type="number"
                    value={newCamera.port}
                    onChange={(e) => setNewCamera(prev => ({ ...prev, port: parseInt(e.target.value) }))}
                    className="bg-gray-700 border-gray-600 text-white"
                  />
                </div>
              <Button onClick={addCamera} disabled={loading} className="w-full">
                {loading ? 'Adding Camera...' : 'Add Camera'}
              </Button>
            </CardContent>
          </Card>
        </TabsContent>

          <TabsContent value="connected-cameras">
            <Card className="bg-gray-800 border-gray-700">
              <CardHeader>
                <CardTitle className="flex items-center gap-2 text-white">
                  <Camera className="w-5 h-5" />
                  Connected Cameras ({cameras.length})
                </CardTitle>
              </CardHeader>
              <CardContent>
              {cameras.length === 0 ? (
                  <div className="text-center py-8">
                    <Camera className="w-16 h-16 mx-auto text-gray-400 mb-4" />
                    <p className="text-gray-400">No cameras connected yet</p>
                    <Button 
                      onClick={() => setActiveTab('add-camera')} 
                      className="mt-4 bg-blue-600 hover:bg-blue-700"
                    >
                      Add Your First Camera
                    </Button>
                  </div>
              ) : (
                <div className="space-y-4">
                    {cameras.map((camera) => (
                      <div key={camera.device_id} className="border border-gray-600 rounded-lg p-4 bg-gray-700">
                        <div className="flex items-center justify-between mb-4">
                          <div className="flex items-center gap-3">
                            <Camera className="w-8 h-8 text-blue-400" />
                            <div>
                              <h4 className="font-semibold text-white">{camera.device_id}</h4>
                              <p className="text-sm text-gray-400">
                                {camera.ddns_url}:{camera.port}
                              </p>
                            </div>
                          </div>
                        <div className="flex items-center gap-2">
                          <Badge variant={camera.status === 'online' ? 'default' : 'secondary'}>
                            {camera.status}
                          </Badge>
                          <Button size="sm" variant="outline">
                            <Monitor className="w-4 h-4 mr-1" />
                            Live View
                          </Button>
                        </div>
                      </div>

                        <div className="space-y-3">
                          <h5 className="font-medium text-white">Detection Settings:</h5>
                        
                        {['fire-smoke', 'fall-detection', 'anpr'].map((usecase) => (
                            <div key={usecase} className="flex items-center justify-between p-3 bg-gray-600 rounded">
                              <div className="flex items-center gap-3">
                                <div className={`w-3 h-3 rounded-full ${
                                  camera.assigned_usecases.includes(usecase) && camera.detection_active
                                    ? 'bg-green-500' 
                                    : 'bg-gray-400'
                                }`} />
                                <span className="capitalize text-white">
                                  {usecase.replace('-', ' ')}
                                </span>
                              </div>
                            <div className="flex items-center gap-2">
                              {camera.assigned_usecases.includes(usecase) && (
                                <Badge variant="outline" className="text-xs">
                                  {camera.detection_active ? 'Active' : 'Configured'}
                                </Badge>
                              )}
                              <Button
                                size="sm"
                                variant={camera.assigned_usecases.includes(usecase) ? "destructive" : "default"}
                                onClick={() => assignUsecase(
                                  camera.device_id, 
                                  usecase, 
                                  !camera.assigned_usecases.includes(usecase)
                                )}
                              >
                                {camera.assigned_usecases.includes(usecase) ? (
                                  <>
                                    <Square className="w-4 h-4 mr-1" />
                                    Stop
                                  </>
                                ) : (
                                  <>
                                    <Play className="w-4 h-4 mr-1" />
                                    Start
                                  </>
                                )}
                              </Button>
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  ))}
                </div>
              )}
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
    </div>
  );
};

export default DirectConnection;