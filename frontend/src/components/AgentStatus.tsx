import { useState, useEffect } from 'react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from './ui/card';
import { Button } from './ui/button';
import { Badge } from './ui/badge';
import { Wifi, WifiOff, RefreshCw, Monitor, Camera, Activity, Clock, MapPin } from 'lucide-react';

interface Alert {
  type: 'success' | 'error';
  title: string;
  message: string;
  source: string;
  priority: 'low' | 'medium' | 'high';
}

interface AgentCamera {
  id: string;
  name: string;
  status: string;
  [key: string]: any;
}

interface AgentInfo {
  cameras?: AgentCamera[];
  last_heartbeat?: string;
  connected_at?: string;
  agent_version?: string;
  frames_received?: number;
  [key: string]: any;
}

interface Agent {
  id: string;
  name: string;
  status: 'connected' | 'disconnected' | 'error';
  cameras: AgentCamera[];
  lastSeen: string | null;
  uptime: number;
  version: string;
  framesReceived: number;
  location?: string;
  cpuUsage?: number;
  memoryUsage?: number;
  networkUsage?: number;
  info?: AgentInfo;
}

interface AgentStatusProps {
  onAddAlert?: (alert: Alert) => void;
}

export function AgentStatus({ onAddAlert }: AgentStatusProps) {
  const [agents, setAgents] = useState<Agent[]>([]);
  const [loading, setLoading] = useState(false);
  const [lastUpdate, setLastUpdate] = useState<Date | null>(null);

  const fetchAgentStatus = async () => {
    try {
      setLoading(true);
      const response = await fetch('https://csense.airivu.in/api/agents/status', {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('csense_auth_token')}`,
        }
      });
      
      if (response.ok) {
        const data = await response.json();
        console.log('Agent status data:', data);
        
        // Transform agent data to include enhanced info
        const transformedAgents: Agent[] = data.agents?.map((agent: any) => ({
          ...agent,
          name: agent.id.replace('agent_', 'Agent '),
          cameras: agent.info?.cameras || [],
          lastSeen: agent.info?.last_heartbeat || agent.info?.connected_at || null,
          uptime: agent.info?.connected_at ? 
            Math.floor((new Date().getTime() - new Date(agent.info.connected_at).getTime()) / 1000) : 0,
          version: agent.info?.agent_version || 'Unknown',
          framesReceived: agent.info?.frames_received || 0,
          status: agent.status as 'connected' | 'disconnected' | 'error'
        })) || [];
        
        setAgents(transformedAgents);
        setLastUpdate(new Date());
        
        if (transformedAgents.length > 0) {
          onAddAlert?.({
            type: 'success',
            title: 'Agents Updated',
            message: `Hi ${data.user_info?.name || 'User'}, found ${transformedAgents.length} of your agent(s). ${transformedAgents.filter(a => a.status === 'connected').length} connected.`,
            source: 'Agent Status',
            priority: 'low'
          });
        }
      } else {
        throw new Error('Failed to fetch agent status');
      }
    } catch (error) {
      console.error('Failed to fetch agent status:', error);
      onAddAlert?.({
        type: 'error',
        title: 'Status Update Failed',
        message: 'Failed to fetch agent status. Please check your connection.',
        source: 'Agent Status',
        priority: 'medium'
      });
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchAgentStatus();
    const interval = setInterval(fetchAgentStatus, 10000); // Update every 10 seconds
    return () => clearInterval(interval);
  }, []);

  const disconnectAgent = async (agentId: string) => {
    try {
      const response = await fetch(`https://csense.airivu.in/api/agents/${agentId}`, {
        method: 'DELETE',
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('csense_auth_token')}`,
        }
      });
      
      if (response.ok) {
        onAddAlert?.({
          type: 'success',
          title: 'Agent Deleted',
          message: `Agent ${agentId} has been deleted.`,
          source: 'Agent Status',
          priority: 'low'
        });
        fetchAgentStatus();
      } else {
        throw new Error('Failed to delete agent');
      }
    } catch (error) {
      onAddAlert?.({
        type: 'error',
        title: 'Delete Failed',
        message: `Failed to delete agent ${agentId}.`,
        source: 'Agent Status',
        priority: 'medium'
      });
    }
  };

  const getStatusBadge = (status: 'connected' | 'disconnected' | 'error') => {
    switch (status) {
      case 'connected':
        return <Badge className="bg-green-600">Connected</Badge>;
      case 'disconnected':
        return <Badge variant="secondary">Disconnected</Badge>;
      case 'error':
        return <Badge className="bg-red-600">Error</Badge>;
      default:
        return <Badge variant="outline">Unknown</Badge>;
    }
  };

  const getConnectionIcon = (status: 'connected' | 'disconnected' | 'error') => {
    return status === 'connected' ? 
      <Wifi className="w-5 h-5 text-green-400" /> : 
      <WifiOff className="w-5 h-5 text-gray-400" />;
  };

  const formatUptime = (seconds: number) => {
    if (!seconds) return 'N/A';
    
    const hours = Math.floor(seconds / 3600);
    const minutes = Math.floor((seconds % 3600) / 60);
    
    if (hours > 0) {
      return `${hours}h ${minutes}m`;
    }
    return `${minutes}m`;
  };

  const formatLastSeen = (timestamp: string | null) => {
    if (!timestamp) return 'Never';
    
    const date = new Date(timestamp);
    const now = new Date();
    const diff = now.getTime() - date.getTime();
    
    if (diff < 60000) return 'Just now';
    if (diff < 3600000) return `${Math.floor(diff / 60000)}m ago`;
    if (diff < 86400000) return `${Math.floor(diff / 3600000)}h ago`;
    
    return date.toLocaleDateString();
  };

  const connectedAgents = agents.filter(agent => agent.status === 'connected');
  const totalCameras = agents.reduce((sum, agent) => sum + (agent.cameras?.length || 0), 0);

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold text-white mb-2">Agent Status</h2>
          <p className="text-gray-400">
            Monitor and manage your personal C.SENSE agents
          </p>
        </div>
        <Button onClick={fetchAgentStatus} disabled={loading} variant="outline">
          <RefreshCw className={`w-4 h-4 mr-2 ${loading ? 'animate-spin' : ''}`} />
          Refresh
        </Button>
      </div>

      {/* Summary Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <Card className="bg-gray-900 border-gray-700">
          <CardContent className="p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-gray-400">Connected Agents</p>
                <p className="text-2xl font-bold text-white">{connectedAgents.length}</p>
              </div>
              <Wifi className="w-8 h-8 text-green-400" />
            </div>
          </CardContent>
        </Card>

        <Card className="bg-gray-900 border-gray-700">
          <CardContent className="p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-gray-400">Total Agents</p>
                <p className="text-2xl font-bold text-white">{agents.length}</p>
              </div>
              <Monitor className="w-8 h-8 text-blue-400" />
            </div>
          </CardContent>
        </Card>

        <Card className="bg-gray-900 border-gray-700">
          <CardContent className="p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-gray-400">Active Cameras</p>
                <p className="text-2xl font-bold text-white">{totalCameras}</p>
              </div>
              <Camera className="w-8 h-8 text-purple-400" />
            </div>
          </CardContent>
        </Card>

        <Card className="bg-gray-900 border-gray-700">
          <CardContent className="p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-gray-400">Last Update</p>
                <p className="text-sm font-medium text-white">
                  {lastUpdate ? lastUpdate.toLocaleTimeString() : 'Never'}
                </p>
              </div>
              <Clock className="w-8 h-8 text-orange-400" />
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Agent List */}
      <Card className="bg-gray-900 border-gray-700">
        <CardHeader>
          <CardTitle className="text-white">Connected Agents</CardTitle>
          <CardDescription>
            Detailed status of all registered agents
          </CardDescription>
        </CardHeader>
        <CardContent>
          {agents.length === 0 ? (
            <div className="text-center py-8">
              <WifiOff className="w-12 h-12 text-gray-500 mx-auto mb-4" />
              <p className="text-gray-400 mb-2">No agents connected</p>
              <p className="text-sm text-gray-500">
                Download and pair an agent to get started
              </p>
            </div>
          ) : (
            <div className="space-y-4">
              {agents.map((agent) => (
                <div
                  key={agent.id}
                  className="flex items-center justify-between p-4 bg-gray-800 rounded-lg border border-gray-700"
                >
                  <div className="flex items-center gap-4">
                    {getConnectionIcon(agent.status)}
                    <div>
                      <div className="flex items-center gap-2">
                        <h3 className="font-medium text-white">{agent.name || agent.id}</h3>
                        {getStatusBadge(agent.status)}
                      </div>
                      <div className="flex items-center gap-4 mt-1 text-sm text-gray-400">
                        <span>ID: {agent.id}</span>
                        {agent.location && (
                          <span className="flex items-center gap-1">
                            <MapPin className="w-3 h-3" />
                            {agent.location}
                          </span>
                        )}
                      </div>
                    </div>
                  </div>

                  <div className="flex items-center gap-6">
                    <div className="text-right">
                      <div className="text-sm text-gray-400">Cameras</div>
                      <div className="font-medium text-white">
                        {agent.cameras?.length || 0}
                      </div>
                    </div>
                    
                    <div className="text-right">
                      <div className="text-sm text-gray-400">Uptime</div>
                      <div className="font-medium text-white">
                        {formatUptime(agent.uptime)}
                      </div>
                    </div>
                    
                    <div className="text-right">
                      <div className="text-sm text-gray-400">Last Seen</div>
                      <div className="font-medium text-white">
                        {formatLastSeen(agent.lastSeen)}
                      </div>
                    </div>

                    {agent.status === 'connected' && (
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => disconnectAgent(agent.id)}
                      >
                        Delete
                      </Button>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Agent Details */}
      {connectedAgents.length > 0 && (
        <Card className="bg-gray-900 border-gray-700">
          <CardHeader>
            <CardTitle className="text-white flex items-center gap-2">
              <Activity className="w-5 h-5" />
              Agent Performance
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {connectedAgents.map((agent) => (
                <div key={agent.id} className="p-4 bg-gray-800 rounded-lg">
                  <h4 className="font-medium text-white mb-2">{agent.name || agent.id}</h4>
                  <div className="space-y-2 text-sm">
                    <div className="flex justify-between">
                      <span className="text-gray-400">CPU Usage:</span>
                      <span className="text-white">{agent.cpuUsage || 'N/A'}%</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-gray-400">Memory:</span>
                      <span className="text-white">{agent.memoryUsage || 'N/A'} MB</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-gray-400">Network:</span>
                      <span className="text-white">{agent.networkUsage || 'N/A'} KB/s</span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-gray-400">Version:</span>
                      <span className="text-white">{agent.version || 'Unknown'}</span>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
