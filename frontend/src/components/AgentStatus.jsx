import React, { useState, useEffect } from 'react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from './ui/card';
import { Button } from './ui/button';
import { Badge } from './ui/badge';
import { Input } from './ui/input';
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from './ui/dialog';
import { Wifi, WifiOff, RefreshCw, Monitor, Camera, Activity, Clock, MapPin, Trash2 } from 'lucide-react';

export function AgentStatus({ onAddAlert }) {
  const [agents, setAgents] = useState([]);
  const [loading, setLoading] = useState(false);
  const [lastUpdate, setLastUpdate] = useState(null);
  const [deleteDialog, setDeleteDialog] = useState({ open: false, agent: null });
  const [deleteCode, setDeleteCode] = useState('');
  const [hoveredAgent, setHoveredAgent] = useState(null);
  const [disconnectDialog, setDisconnectDialog] = useState({ open: false, agent: null });

  const fetchAgentStatus = async () => {
    try {
      setLoading(true);
      const token = localStorage.getItem('csense_auth_token');
      const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'https://csense.airivu.in';
      
      // Use the correct endpoint for agent status
      const response = await fetch(`${API_BASE_URL}/api/agents/status`, {
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        }
      });
      
      if (response.ok) {
        const data = await response.json();
        console.log('Agent status data:', data);
        
        // Transform agent data to include enhanced info
        const transformedAgents = data.agents?.map(agent => ({
          ...agent,
          name: agent.id.replace('agent_', 'Agent '),
          cameras: agent.info?.cameras || [],
          lastSeen: agent.info?.last_heartbeat || agent.info?.connected_at,
          uptime: agent.info?.connected_at ? 
            Math.floor((new Date() - new Date(agent.info.connected_at)) / 1000) : 0,
          version: agent.info?.agent_version || 'Unknown',
          framesReceived: agent.info?.frames_received || 0
        })) || [];
        
        setAgents(transformedAgents);
        setLastUpdate(new Date());
        
        if (transformedAgents.length > 0) {
          onAddAlert?.({
            type: 'success',
            title: 'Agents Updated',
            message: `Found ${transformedAgents.length} agent(s). ${transformedAgents.filter(a => a.status === 'connected').length} connected.`,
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

  const disconnectAgent = async (agentId) => {
    try {
      const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'https://csense.airivu.in';
      const response = await fetch(`${API_BASE_URL}/api/agents/${agentId}`, {
        method: 'DELETE',
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('csense_auth_token')}`,
        }
      });
      
      if (response.ok) {
        onAddAlert?.({
          type: 'success',
          title: 'Agent Disconnected',
          message: `Agent ${agentId} has been disconnected.`,
          source: 'Agent Status',
          priority: 'low'
        });
        fetchAgentStatus();
      } else {
        throw new Error('Failed to disconnect agent');
      }
    } catch (error) {
      onAddAlert?.({
        type: 'error',
        title: 'Disconnect Failed',
        message: `Failed to disconnect agent ${agentId}.`,
        source: 'Agent Status',
        priority: 'medium'
      });
    }
  };

  const handleDeleteClick = (agent) => {
    if (agent.status === 'connected') {
      setDisconnectDialog({ open: true, agent });
      return;
    }
    
    setDeleteDialog({ open: true, agent });
    setDeleteCode('');
  };

  const extractAgentCode = (agentId) => {
    // Extract code from agent_SDL46H_175553751 -> SDL46H
    const match = agentId.match(/agent_([A-Z0-9]+)_/);
    return match ? match[1] : agentId;
  };

  const handleDeleteConfirm = async () => {
    const agent = deleteDialog.agent;
    const expectedCode = extractAgentCode(agent.id);
    
    if (!agent || deleteCode !== expectedCode) {
      onAddAlert?.({
        type: 'error',
        title: 'Invalid Agent Code',
        message: `Please enter the correct agent code "${expectedCode}" to confirm deletion.`,
        source: 'Agent Status',
        priority: 'medium'
      });
      return;
    }

    try {
      const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'https://csense.airivu.in';
      const response = await fetch(`${API_BASE_URL}/api/agents/${agent.id}`, {
        method: 'DELETE',
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('csense_auth_token')}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          confirmation_code: deleteCode
        })
      });
      
      if (response.ok) {
        onAddAlert?.({
          type: 'success',
          title: 'Agent Deleted',
          message: `Agent ${agent.id} has been permanently deleted.`,
          source: 'Agent Status',
          priority: 'low'
        });
        setDeleteDialog({ open: false, agent: null });
        setDeleteCode('');
        fetchAgentStatus();
      } else {
        throw new Error('Failed to delete agent');
      }
    } catch (error) {
      onAddAlert?.({
        type: 'error',
        title: 'Delete Failed',
        message: `Failed to delete agent ${agent.id}.`,
        source: 'Agent Status',
        priority: 'medium'
      });
    }
  };

  const closeDeleteDialog = () => {
    setDeleteDialog({ open: false, agent: null });
    setDeleteCode('');
  };

  const getStatusBadge = (status) => {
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

  const getConnectionIcon = (status) => {
    return status === 'connected' ? 
      <Wifi className="w-5 h-5 text-green-400" /> : 
      <WifiOff className="w-5 h-5 text-gray-400" />;
  };

  const formatUptime = (seconds) => {
    if (!seconds) return 'N/A';
    
    const hours = Math.floor(seconds / 3600);
    const minutes = Math.floor((seconds % 3600) / 60);
    
    if (hours > 0) {
      return `${hours}h ${minutes}m`;
    }
    return `${minutes}m`;
  };

  const formatLastSeen = (timestamp) => {
    if (!timestamp) return 'Never';
    
    const date = new Date(timestamp);
    const now = new Date();
    const diff = now - date;
    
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
            Monitor and manage your connected C.SENSE agents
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
                  className="flex items-center justify-between p-4 bg-gray-800 rounded-lg border border-gray-700 group"
                  onMouseEnter={() => setHoveredAgent(agent.id)}
                  onMouseLeave={() => setHoveredAgent(null)}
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
                    
                    <div className="text-right relative">
                      <div className="text-sm text-gray-400">Last Seen</div>
                      <div className="font-medium text-white flex items-center gap-2">
                        {formatLastSeen(agent.lastSeen)}
                        {hoveredAgent === agent.id && (
                          <button
                            onClick={() => handleDeleteClick(agent)}
                            className="opacity-0 group-hover:opacity-100 transition-opacity duration-200 p-1 hover:bg-red-600 rounded"
                            title="Delete Agent"
                          >
                            <Trash2 className="w-4 h-4 text-red-400 hover:text-white" />
                          </button>
                        )}
                      </div>
                    </div>

                    {agent.status === 'connected' && (
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => disconnectAgent(agent.id)}
                      >
                        Disconnect
                      </Button>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>

      {/* Disconnect Required Dialog */}
      <Dialog open={disconnectDialog.open} onOpenChange={() => setDisconnectDialog({ open: false, agent: null })}>
        <DialogContent className="bg-gray-900 border-gray-700">
          <DialogHeader>
            <DialogTitle className="text-white">Cannot Delete Connected Agent</DialogTitle>
            <DialogDescription className="text-gray-400">
              Please disconnect the agent before deleting it.
            </DialogDescription>
          </DialogHeader>
          
          <DialogFooter>
            <Button 
              variant="outline" 
              onClick={() => setDisconnectDialog({ open: false, agent: null })}
            >
              Cancel
            </Button>
            <Button
              onClick={() => {
                setDisconnectDialog({ open: false, agent: null });
                disconnectAgent(disconnectDialog.agent?.id);
              }}
              className="bg-blue-600 hover:bg-blue-700"
            >
              Disconnect Agent
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Delete Confirmation Dialog */}
      <Dialog open={deleteDialog.open} onOpenChange={closeDeleteDialog}>
        <DialogContent className="bg-gray-900 border-gray-700">
          <DialogHeader>
            <DialogTitle className="text-white">Delete Agent</DialogTitle>
            <DialogDescription className="text-gray-400">
              This action cannot be undone. Please type the agent ID to confirm deletion.
            </DialogDescription>
          </DialogHeader>
          
          {deleteDialog.agent && (
            <div className="space-y-4">
              <div className="p-3 bg-gray-800 rounded border border-gray-700">
                <p className="text-sm text-gray-400">Agent to delete:</p>
                <p className="font-medium text-white">{deleteDialog.agent.id}</p>
              </div>
              
              <div>
                <label className="text-sm text-gray-400 block mb-2">
                  Type agent code to confirm:
                </label>
                <Input
                  value={deleteCode}
                  onChange={(e) => setDeleteCode(e.target.value)}
                  placeholder={extractAgentCode(deleteDialog.agent.id)}
                  className="bg-gray-800 border-gray-600 text-white"
                />
              </div>
            </div>
          )}
          
          <DialogFooter>
            <Button variant="outline" onClick={closeDeleteDialog}>
              Cancel
            </Button>
            <Button
              variant="destructive"
              onClick={handleDeleteConfirm}
              disabled={!deleteCode || deleteCode !== extractAgentCode(deleteDialog.agent?.id || '')}
              className="bg-red-600 hover:bg-red-700"
            >
              Delete Agent
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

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