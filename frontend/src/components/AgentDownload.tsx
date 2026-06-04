import { useState, useEffect } from 'react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from './ui/card';
import { Button } from './ui/button';
import { Badge } from './ui/badge';
import { Download, Monitor, Smartphone, HardDrive, Check, AlertCircle } from 'lucide-react';

interface AgentInfo {
  version: string;
  size: {
    [key: string]: string;
  };
}

interface Platform {
  id: 'windows' | 'macos' | 'linux';
  name: string;
  description: string;
  recommended: boolean;
}

interface DownloadStatus {
  [key: string]: 'downloading' | 'completed' | 'error' | null;
}

interface Alert {
  type: 'success' | 'error';
  title: string;
  message: string;
  source: string;
  priority: 'low' | 'medium' | 'high';
}

interface AgentDownloadProps {
  onAddAlert?: (alert: Alert) => void;
}

export function AgentDownload({ onAddAlert }: AgentDownloadProps) {
  const [platform, setPlatform] = useState<'windows' | 'macos' | 'linux'>('windows');
  const [downloadStatus, setDownloadStatus] = useState<DownloadStatus>({});
  const [agentInfo] = useState<AgentInfo>({
    version: '2.0.0',
    size: {
      windows: '15.2 MB',
      macos: '14.8 MB',
      linux: '13.9 MB'
    }
  });

  useEffect(() => {
    // Detect platform
    const userAgent = navigator.userAgent.toLowerCase();
    if (userAgent.includes('mac')) {
      setPlatform('macos');
    } else if (userAgent.includes('linux')) {
      setPlatform('linux');
    } else {
      setPlatform('windows');
    }
  }, []);

  const downloadAgent = (targetPlatform: 'windows' | 'macos' | 'linux') => {
    const filename = getFilename(targetPlatform);
    const link = document.createElement('a');
    link.href = `https://csense.airivu.in/${filename}`;
    link.download = filename;
    link.click();
    
    onAddAlert?.({
      type: 'success',
      title: 'Agent Downloaded',
      message: `${filename} download started. Follow the installation instructions below.`,
      source: 'Agent Download',
      priority: 'low'
    });
  };

  const downloadCertificate = () => {
    const link = document.createElement('a');
    link.href = 'https://csense.airivu.in/MyAppTestCert.cer';
    link.download = 'MyAppTestCert.cer';
    link.click();
    
    onAddAlert?.({
      type: 'success',
      title: 'Certificate Downloaded',
      message: 'Certificate downloaded. Install it before running the agent.',
      source: 'Agent Download',
      priority: 'low'
    });
  };

  const getFilename = (targetPlatform: 'windows' | 'macos' | 'linux'): string => {
    switch (targetPlatform) {
      case 'windows': return 'csense-agent-gui.exe';
      case 'macos': return 'csense-agent-macos';
      case 'linux': return 'csense-agent-linux';
      default: return 'csense-agent';
    }
  };

  const getIcon = (targetPlatform: 'windows' | 'macos' | 'linux') => {
    switch (targetPlatform) {
      case 'windows': return <Monitor className="w-5 h-5" />;
      case 'macos': return <Smartphone className="w-5 h-5" />;
      case 'linux': return <HardDrive className="w-5 h-5" />;
      default: return <Download className="w-5 h-5" />;
    }
  };

  const getButtonContent = (targetPlatform: 'windows' | 'macos' | 'linux') => {
    const status = downloadStatus[targetPlatform];
    
    if (status === 'downloading') {
      return (
        <>
          <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white mr-2"></div>
          Downloading...
        </>
      );
    }
    
    if (status === 'completed') {
      return (
        <>
          <Check className="w-4 h-4 mr-2" />
          Downloaded
        </>
      );
    }
    
    if (status === 'error') {
      return (
        <>
          <AlertCircle className="w-4 h-4 mr-2" />
          Retry Download
        </>
      );
    }
    
    return (
      <>
        <Download className="w-4 h-4 mr-2" />
        Download for {targetPlatform.charAt(0).toUpperCase() + targetPlatform.slice(1)}
      </>
    );
  };

  const platforms: Platform[] = [
    {
      id: 'windows',
      name: 'Windows',
      description: 'Windows 10/11 (64-bit)',
      recommended: platform === 'windows'
    },
    {
      id: 'macos',
      name: 'macOS',
      description: 'macOS 10.15+ (Intel/Apple Silicon)',
      recommended: platform === 'macos'
    },
    {
      id: 'linux',
      name: 'Linux',
      description: 'Ubuntu 20.04+ / CentOS 8+ (64-bit)',
      recommended: platform === 'linux'
    }
  ];

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-2xl font-bold text-white mb-2">Download C.SENSE Agent</h2>
        <p className="text-gray-400">
          Download the agent application to connect your cameras to the C.SENSE monitoring system.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {platforms.map((platformInfo) => (
          <Card key={platformInfo.id} className="bg-gray-900 border-gray-700 relative">
            {platformInfo.recommended && (
              <Badge className="absolute -top-2 -right-2 bg-blue-600">
                Recommended
              </Badge>
            )}
            <CardHeader>
              <CardTitle className="text-white flex items-center gap-2">
                {getIcon(platformInfo.id)}
                {platformInfo.name}
              </CardTitle>
              <CardDescription>{platformInfo.description}</CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="text-sm text-gray-300">
                <div>Version: {agentInfo.version}</div>
                <div>Size: {agentInfo.size[platformInfo.id]}</div>
              </div>
              
              <Button
                onClick={() => downloadAgent(platformInfo.id)}
                className="w-full"
              >
                <Download className="w-4 h-4 mr-2" />
                Download for {platformInfo.name}
              </Button>
            </CardContent>
          </Card>
        ))}
      </div>

      {/* Certificate Download Section */}
      <Card className="bg-gray-900 border-gray-700">
        <CardHeader>
          <CardTitle className="text-white">Security Certificate</CardTitle>
          <CardDescription>
            Download and install the certificate to trust the agent
          </CardDescription>
        </CardHeader>
        <CardContent>
          <Button
            onClick={downloadCertificate}
            className="w-full mb-4"
            variant="outline"
          >
            <Download className="w-4 h-4 mr-2" />
            Download Certificate (MyAppTestCert.cer)
          </Button>
          
          <div className="text-sm text-gray-300 space-y-2">
            <p><strong>Installation Steps:</strong></p>
            <ol className="list-decimal list-inside space-y-1">
              <li>Download the certificate file above</li>
              <li>Double-click MyAppTestCert.cer</li>
              <li>Click "Install Certificate" → "Local Machine"</li>
              <li>Choose "Trusted Root Certification Authorities"</li>
              <li>Click "Yes" when Windows asks for confirmation</li>
            </ol>
          </div>
        </CardContent>
      </Card>

      {/* Installation Instructions */}
      <Card className="bg-gray-900 border-gray-700">
        <CardHeader>
          <CardTitle className="text-white">Installation Instructions</CardTitle>
          <CardDescription>
            Follow these steps after downloading the agent
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <div>
              <h4 className="font-medium text-white mb-2 flex items-center gap-2">
                <Monitor className="w-4 h-4" />
                Windows
              </h4>
              <ol className="text-sm text-gray-300 space-y-1 list-decimal list-inside">
                <li><strong>Download and install certificate first</strong></li>
                <li>Download csense-agent-gui.exe</li>
                <li>Double-click to run (GUI will open automatically)</li>
                <li>Windows will show Publisher: MyAppTestCert (trusted)</li>
                <li><strong>Enter pair code from web interface</strong></li>
                <li><strong>Add cameras using the GUI interface</strong></li>
                <li><strong>Service Mode:</strong> Run install-service.bat for background operation</li>
              </ol>
            </div>
            
            <div>
              <h4 className="font-medium text-white mb-2 flex items-center gap-2">
                <Smartphone className="w-4 h-4" />
                macOS
              </h4>
              <ol className="text-sm text-gray-300 space-y-1 list-decimal list-inside">
                <li>Download csense-agent-macos</li>
                <li>Open Terminal and navigate to download folder</li>
                <li>Run: chmod +x csense-agent-macos</li>
                <li>Run: ./csense-agent-macos --gui</li>
                <li>Allow in System Preferences → Security if prompted</li>
              </ol>
            </div>
            
            <div>
              <h4 className="font-medium text-white mb-2 flex items-center gap-2">
                <HardDrive className="w-4 h-4" />
                Linux
              </h4>
              <ol className="text-sm text-gray-300 space-y-1 list-decimal list-inside">
                <li>Download csense-agent-linux</li>
                <li>Open terminal and navigate to download folder</li>
                <li>Run: chmod +x csense-agent-linux</li>
                <li>Run: ./csense-agent-linux</li>
                <li>For GUI mode: Install X11 libraries first</li>
              </ol>
            </div>
          </div>
        </CardContent>
      </Card>

      {/* Agent Connection Setup */}
      <Card className="bg-gray-900 border-gray-700">
        <CardHeader>
          <CardTitle className="text-white">Agent Connection Setup</CardTitle>
          <CardDescription>
            How to connect your agent to the C.SENSE web interface
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="bg-blue-900/20 border border-blue-700 rounded-lg p-4">
            <h4 className="font-medium text-blue-300 mb-2">Step 1: Get Pair Code</h4>
            <p className="text-sm text-gray-300">Generate a pair code from this web interface to connect your agent.</p>
          </div>
          
          <div className="bg-green-900/20 border border-green-700 rounded-lg p-4">
            <h4 className="font-medium text-green-300 mb-2">Step 2: Enter Pair Code in Agent</h4>
            <ul className="text-sm text-gray-300 space-y-1">
              <li>• Open the agent application on your device</li>
              <li>• Enter the pair code when prompted</li>
              <li>• Agent will connect to this web interface</li>
            </ul>
          </div>
          
          <div className="bg-purple-900/20 border border-purple-700 rounded-lg p-4">
            <h4 className="font-medium text-purple-300 mb-2">Step 3: Add Cameras</h4>
            <ul className="text-sm text-gray-300 space-y-1">
              <li>• Use agent GUI to add RTSP camera streams</li>
              <li>• Configure camera settings and detection zones</li>
              <li>• Cameras will appear in this web interface</li>
            </ul>
          </div>
        </CardContent>
      </Card>

      {/* System Requirements */}
      <Card className="bg-gray-900 border-gray-700">
        <CardHeader>
          <CardTitle className="text-white">System Requirements</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            <div>
              <h4 className="font-medium text-white mb-2">Minimum Requirements</h4>
              <ul className="text-sm text-gray-300 space-y-1">
                <li>• 2 GB RAM</li>
                <li>• 100 MB free disk space</li>
                <li>• Network connectivity</li>
                <li>• Access to RTSP camera streams</li>
              </ul>
            </div>
            <div>
              <h4 className="font-medium text-white mb-2">Recommended</h4>
              <ul className="text-sm text-gray-300 space-y-1">
                <li>• 4 GB RAM or more</li>
                <li>• SSD storage</li>
                <li>• Gigabit network connection</li>
                <li>• Dedicated machine for multiple cameras</li>
              </ul>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
