import { useState } from 'react';
import { Tabs, TabsContent, TabsList, TabsTrigger } from './ui/tabs';
import { Download, Wifi, Monitor, Camera } from 'lucide-react';
import { AgentDownload } from './AgentDownload';
import { AgentPairing } from './AgentPairing';
import { AgentStatus } from './AgentStatus';
// import { CameraViaAgent } from './CameraViaAgent';

interface AgentManagerProps {
  onNavigateToTab?: (tab: string) => void;
  onAddAlert?: (alert: any) => void;
}

export function AgentManager({ onAddAlert }: AgentManagerProps) {
  const [activeTab, setActiveTab] = useState('download');



  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-3xl font-bold text-white">Agent Management</h1>
          <p className="text-gray-400 mt-2">Download, pair, and manage C.S.E.N.S.E agents for remote camera monitoring</p>
        </div>
      </div>

      <Tabs value={activeTab} onValueChange={setActiveTab} className="w-full">
        <TabsList className="grid w-full grid-cols-4 bg-gray-800">
          <TabsTrigger value="download" className="flex items-center gap-2">
            <Download className="w-4 h-4" />
            Download
          </TabsTrigger>
          <TabsTrigger value="pairing" className="flex items-center gap-2">
            <Wifi className="w-4 h-4" />
            Pairing
          </TabsTrigger>
          <TabsTrigger value="status" className="flex items-center gap-2">
            <Monitor className="w-4 h-4" />
            Status
          </TabsTrigger>
          <TabsTrigger value="cameras" className="flex items-center gap-2">
            <Camera className="w-4 h-4" />
            Cameras
          </TabsTrigger>
        </TabsList>

        <TabsContent value="download" className="mt-6">
          <AgentDownload onAddAlert={onAddAlert} />
        </TabsContent>

        <TabsContent value="pairing" className="mt-6">
          <AgentPairing onAddAlert={onAddAlert} />
        </TabsContent>

        <TabsContent value="status" className="mt-6">
          <AgentStatus onAddAlert={onAddAlert} />
        </TabsContent>

        <TabsContent value="cameras" className="mt-6">
          <div className="text-center text-gray-400 py-8">Camera management via agent coming soon...</div>
        </TabsContent>
      </Tabs>
    </div>
  );
}