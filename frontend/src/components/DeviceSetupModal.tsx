import React, { useState } from 'react';
import { X, Monitor, Plus, Loader, TestTube, CheckCircle, XCircle, AlertCircle, Play } from 'lucide-react';
// import { RTSPStreamTester } from './RTSPStreamTester';

interface DeviceSetupModalProps {
  onClose: () => void;
  onDeviceAdded: () => void;
}

interface TestResults {
  overall_status?: string;
  credentials_valid?: boolean;
  ports?: {
    [key: string]: {
      port: number;
      status: string;
      purpose: string;
      error?: string;
    };
  };
  sample_rtsp_url?: string;
  device_info?: {
    name?: string;
    model?: string;
  };
  error?: string;
}

export const DeviceSetupModal: React.FC<DeviceSetupModalProps> = ({ onClose, onDeviceAdded }) => {
  const [formData, setFormData] = useState({
    name: '',
    device_type: 'hikvision',
    ddns_url: '',
    http_port: 80,
    rtsp_port: 554,
    server_port: 8000,
    username: 'admin',
    password: '',
    camera_count: 4
  });
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isTesting, setIsTesting] = useState(false);
  const [testResults, setTestResults] = useState<TestResults | null>(null);
  const [showRTSPTester, setShowRTSPTester] = useState(false);
  const [error, setError] = useState('');

  const handleDeviceTypeChange = (deviceType: string) => {
    let defaultPorts = { http_port: 80, rtsp_port: 554, server_port: 8000 };
    
    if (deviceType === 'hikvision') {
      defaultPorts = { http_port: 80, rtsp_port: 554, server_port: 8000 };
    } else if (deviceType === 'dahua') {
      defaultPorts = { http_port: 80, rtsp_port: 554, server_port: 37777 };
    } else if (deviceType === 'cp_plus') {
      defaultPorts = { http_port: 80, rtsp_port: 554, server_port: 37777 };
    }
    
    setFormData({ ...formData, device_type: deviceType, ...defaultPorts });
  };

  const handleTest = async () => {
    setIsTesting(true);
    setTestResults(null);
    setError('');

    try {
      const token = localStorage.getItem('csense_auth_token');
      const response = await fetch('/api/devices/test', {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify(formData)
      });

      const results = await response.json();
      setTestResults(results);
    } catch (error) {
      setError('Test failed: Network error');
    } finally {
      setIsTesting(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsSubmitting(true);
    setError('');

    try {
      const token = localStorage.getItem('csense_auth_token');
      const response = await fetch('/api/devices', {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify(formData)
      });

      if (response.ok) {
        onDeviceAdded();
      } else {
        const errorData = await response.json();
        setError(errorData.detail || 'Failed to add device');
      }
    } catch (error) {
      setError('Network error occurred');
    } finally {
      setIsSubmitting(false);
    }
  };

  const getPortStatusIcon = (status: string) => {
    if (status === 'accessible') return <CheckCircle className="w-4 h-4 text-green-400" />;
    if (status === 'failed') return <XCircle className="w-4 h-4 text-red-400" />;
    return <AlertCircle className="w-4 h-4 text-yellow-400" />;
  };

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
      <div className="bg-gray-800 rounded-lg p-6 w-full max-w-md mx-4">
        <div className="flex items-center justify-between mb-6">
          <div className="flex items-center">
            <Monitor className="w-6 h-6 text-blue-400 mr-2" />
            <h2 className="text-xl font-semibold text-white">Add DVR/NVR Device</h2>
          </div>
          <button onClick={onClose} className="text-gray-400 hover:text-white">
            <X className="w-6 h-6" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-gray-300 text-sm font-medium mb-2">
              Device Name
            </label>
            <input
              type="text"
              value={formData.name}
              onChange={(e) => setFormData({ ...formData, name: e.target.value })}
              className="w-full p-3 bg-gray-700 border border-gray-600 rounded-lg text-white focus:border-blue-500 focus:outline-none"
              placeholder="My DVR Device"
              required
            />
          </div>

          <div>
            <label className="block text-gray-300 text-sm font-medium mb-2">
              Device Type
            </label>
            <select
              value={formData.device_type}
              onChange={(e) => handleDeviceTypeChange(e.target.value)}
              className="w-full p-3 bg-gray-700 border border-gray-600 rounded-lg text-white focus:border-blue-500 focus:outline-none"
            >
              <option value="hikvision">Hikvision</option>
              <option value="dahua">Dahua</option>
              <option value="tvt">TVT</option>
              <option value="cp_plus">CP Plus</option>
              <option value="uniview">Uniview</option>
              <option value="generic">Generic</option>
            </select>
          </div>

          <div>
            <label className="block text-gray-300 text-sm font-medium mb-2">
              DDNS URL
            </label>
            <input
              type="text"
              value={formData.ddns_url}
              onChange={(e) => setFormData({ ...formData, ddns_url: e.target.value })}
              className="w-full p-3 bg-gray-700 border border-gray-600 rounded-lg text-white focus:border-blue-500 focus:outline-none"
              placeholder="mydvr.ddns.net"
              required
            />
          </div>

          <div className="grid grid-cols-3 gap-3">
            <div>
              <label className="block text-gray-300 text-sm font-medium mb-2">
                HTTP Port
              </label>
              <input
                type="number"
                value={formData.http_port}
                onChange={(e) => setFormData({ ...formData, http_port: parseInt(e.target.value) })}
                className="w-full p-3 bg-gray-700 border border-gray-600 rounded-lg text-white focus:border-blue-500 focus:outline-none"
                placeholder="80"
                required
              />
              <p className="text-xs text-gray-400 mt-1">Web interface</p>
            </div>
            <div>
              <label className="block text-gray-300 text-sm font-medium mb-2">
                RTSP Port
              </label>
              <input
                type="number"
                value={formData.rtsp_port}
                onChange={(e) => setFormData({ ...formData, rtsp_port: parseInt(e.target.value) })}
                className="w-full p-3 bg-gray-700 border border-gray-600 rounded-lg text-white focus:border-blue-500 focus:outline-none"
                placeholder="554"
                required
              />
              <p className="text-xs text-gray-400 mt-1">Video streaming</p>
            </div>
            <div>
              <label className="block text-gray-300 text-sm font-medium mb-2">
                Server Port
              </label>
              <input
                type="number"
                value={formData.server_port}
                onChange={(e) => setFormData({ ...formData, server_port: parseInt(e.target.value) })}
                className="w-full p-3 bg-gray-700 border border-gray-600 rounded-lg text-white focus:border-blue-500 focus:outline-none"
                placeholder="8000"
                required
              />
              <p className="text-xs text-gray-400 mt-1">Mobile apps</p>
            </div>
          </div>

          <div>
            <label className="block text-gray-300 text-sm font-medium mb-2">
              Username
            </label>
            <input
              type="text"
              value={formData.username}
              onChange={(e) => setFormData({ ...formData, username: e.target.value })}
              className="w-full p-3 bg-gray-700 border border-gray-600 rounded-lg text-white focus:border-blue-500 focus:outline-none"
              required
            />
          </div>

          <div>
            <label className="block text-gray-300 text-sm font-medium mb-2">
              Password
            </label>
            <input
              type="password"
              value={formData.password}
              onChange={(e) => setFormData({ ...formData, password: e.target.value })}
              className="w-full p-3 bg-gray-700 border border-gray-600 rounded-lg text-white focus:border-blue-500 focus:outline-none"
              required
            />
          </div>

          <div>
            <label className="block text-gray-300 text-sm font-medium mb-2">
              Number of Cameras
            </label>
            <select
              value={formData.camera_count}
              onChange={(e) => setFormData({ ...formData, camera_count: parseInt(e.target.value) })}
              className="w-full p-3 bg-gray-700 border border-gray-600 rounded-lg text-white focus:border-blue-500 focus:outline-none"
            >
              <option value={1}>1 Camera</option>
              <option value={2}>2 Cameras</option>
              <option value={4}>4 Cameras</option>
              <option value={8}>8 Cameras</option>
              <option value={16}>16 Cameras</option>
              <option value={32}>32 Cameras</option>
            </select>
            <p className="text-xs text-gray-400 mt-1">Number of camera channels to create</p>
          </div>

          <div className="flex space-x-3">
            <button
              type="button"
              onClick={handleTest}
              disabled={isTesting || !formData.ddns_url || !formData.password}
              className="flex-1 px-4 py-2 bg-purple-600 hover:bg-purple-700 text-white rounded-lg transition-colors flex items-center justify-center disabled:opacity-50"
            >
              {isTesting ? (
                <>
                  <Loader className="w-4 h-4 mr-2 animate-spin" />
                  Testing...
                </>
              ) : (
                <>
                  <TestTube className="w-4 h-4 mr-2" />
                  Test Connection
                </>
              )}
            </button>
            
            {testResults && testResults.credentials_valid && testResults.overall_status !== 'poor' && (
              <button
                type="button"
                onClick={() => setShowRTSPTester(true)}
                className="flex-1 px-4 py-2 bg-orange-600 hover:bg-orange-700 text-white rounded-lg transition-colors flex items-center justify-center"
              >
                <Play className="w-4 h-4 mr-2" />
                Test Stream
              </button>
            )}
          </div>

          {testResults && (
            <div className="p-4 bg-gray-700 rounded-lg">
              <div className="flex items-center justify-between mb-3">
                <h4 className="text-white font-medium">Connection Test Results</h4>
                <div className="flex items-center">
                  {testResults.credentials_valid ? (
                    <>
                      <CheckCircle className="w-4 h-4 text-green-400 mr-1" />
                      <span className="text-xs text-green-400">Credentials Valid</span>
                    </>
                  ) : testResults.overall_status === 'credentials_invalid' ? (
                    <>
                      <XCircle className="w-4 h-4 text-red-400 mr-1" />
                      <span className="text-xs text-red-400">Invalid Credentials</span>
                    </>
                  ) : null}
                </div>
              </div>
              
              {testResults.device_info && (
                <div className="mb-3 p-2 bg-gray-800 rounded">
                  <p className="text-xs text-gray-400 mb-1">Device Info:</p>
                  <p className="text-sm text-white">{testResults.device_info.name || 'Unknown Device'}</p>
                  {testResults.device_info.model && (
                    <p className="text-xs text-gray-400">Model: {testResults.device_info.model}</p>
                  )}
                </div>
              )}
              
              <div className="space-y-2">
                {Object.entries(testResults.ports || {}).map(([portType, portInfo]: [string, any]) => (
                  <div key={portType} className="flex items-center justify-between">
                    <div className="flex items-center">
                      {getPortStatusIcon(portInfo.status)}
                      <span className="ml-2 text-sm text-gray-300 capitalize">
                        {portType} Port ({portInfo.port})
                      </span>
                    </div>
                    <span className={`text-xs px-2 py-1 rounded ${
                      portInfo.status === 'accessible' ? 'bg-green-900 text-green-300' :
                      portInfo.status === 'failed' ? 'bg-red-900 text-red-300' :
                      'bg-yellow-900 text-yellow-300'
                    }`}>
                      {portInfo.status}
                    </span>
                  </div>
                ))}
              </div>
              {testResults.sample_rtsp_url && (
                <div className="mt-3 p-2 bg-gray-800 rounded">
                  <p className="text-xs text-gray-400 mb-1">Sample RTSP URL:</p>
                  <p className="text-xs text-green-400 font-mono break-all">
                    {testResults.sample_rtsp_url}
                  </p>
                </div>
              )}
            </div>
          )}

          {error && (
            <div className="p-3 bg-red-900/20 border border-red-500 rounded-lg">
              <p className="text-red-400 text-sm">{error}</p>
            </div>
          )}

          <div className="flex space-x-3 pt-4">
            <button
              type="button"
              onClick={onClose}
              className="flex-1 px-4 py-2 bg-gray-600 hover:bg-gray-500 text-white rounded-lg transition-colors"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={isSubmitting}
              className="flex-1 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg transition-colors flex items-center justify-center disabled:opacity-50"
            >
              {isSubmitting ? (
                <>
                  <Loader className="w-4 h-4 mr-2 animate-spin" />
                  Adding...
                </>
              ) : (
                <>
                  <Plus className="w-4 h-4 mr-2" />
                  Add Device
                </>
              )}
            </button>
          </div>
        </form>
      </div>
      
      {showRTSPTester && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-gray-800 rounded-lg p-6 w-full max-w-md">
            <div className="text-center text-white py-8">
              RTSP Stream Tester - Coming Soon
              <button onClick={() => setShowRTSPTester(false)} className="block mx-auto mt-4 bg-gray-600 px-4 py-2 rounded">Close</button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};