/**
 * Enhanced Camera Management Component with Use Case Integration
 * Backend Reference: api_routes.py, usecase_service.py
 */

import React, { useState, useEffect } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from './ui/card';
import { Button } from './ui/button';
import { Badge } from './ui/badge';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from './ui/select';
import { Checkbox } from './ui/checkbox';
import { Label } from './ui/label';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger } from './ui/dialog';
import { Camera, Play, Square, Settings, Zap, Shield } from 'lucide-react';
import { toast } from 'sonner';

interface Camera {
  id: string;
  name: string;
  location: string;
  assigned_usecase: string[];
  active_usecase: string[];
  detection_active: boolean;
  is_online: boolean;
  rtsp_url: string;
}

interface UseCase {
  usecase_id: string;
  name: string;
  description: string;
  is_default: boolean;
}

const EnhancedCameraManagement: React.FC = () => {
  const [cameras, setCameras] = useState<Camera[]>([]);
  const [availableUseCases, setAvailableUseCases] = useState<UseCase[]>([]);
  const [selectedCamera, setSelectedCamera] = useState<Camera | null>(null);
  const [isAssignModalOpen, setIsAssignModalOpen] = useState(false);
  const [selectedUseCases, setSelectedUseCases] = useState<string[]>([]);
  const [loading, setLoading] = useState(false);

  const currentUser = JSON.parse(localStorage.getItem('user') || '{}');
  const token = localStorage.getItem('token');

  useEffect(() => {
    fetchCameras();
    fetchAvailableUseCases();
  }, []);

  const fetchCameras = async () => {
    try {
      const response = await fetch('/api/cameras', {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      const data = await response.json();
      setCameras(data.cameras || []);
    } catch (error) {
      console.error('Error fetching cameras:', error);
    }
  };

  const fetchAvailableUseCases = async () => {
    try {
      const response = await fetch(`/api/usecases/available/${currentUser.id}`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      const data = await response.json();
      if (data.success) {
        setAvailableUseCases(data.data);
      }
    } catch (error) {
      console.error('Error fetching use cases:', error);
    }
  };

  const openAssignModal = (camera: Camera) => {
    setSelectedCamera(camera);
    setSelectedUseCases(camera.assigned_usecase || []);
    setIsAssignModalOpen(true);
  };

  const handleAssignUseCases = async () => {
    if (!selectedCamera) return;

    setLoading(true);
    try {
      // Stop all current detections first
      if (selectedCamera.active_usecase.length > 0) {
        await stopDetection(selectedCamera.id);
      }

      // Assign new use cases
      for (const usecaseId of selectedUseCases) {
        const response = await fetch(`/api/cameras/${selectedCamera.id}/assign-detection`, {
          method: 'PUT',
          headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${token}`
          },
          body: JSON.stringify({
            detection_type: usecaseId
          })
        });

        const data = await response.json();
        if (data.status !== 'success') {
          throw new Error(`Failed to assign ${usecaseId}`);
        }
      }

      toast.success('Use cases assigned successfully');
      setIsAssignModalOpen(false);
      fetchCameras();
    } catch (error) {
      toast.error('Error assigning use cases');
      console.error('Assignment error:', error);
    } finally {
      setLoading(false);
    }
  };

  const startDetection = async (cameraId: string, usecaseId: string) => {
    try {
      const response = await fetch(`/api/cameras/${cameraId}/assign-detection`, {
        method: 'PUT',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify({
          detection_type: usecaseId
        })
      });

      const data = await response.json();
      if (data.status === 'success') {
        toast.success(`${usecaseId} detection started`);
        fetchCameras();
      } else {
        toast.error(data.message || 'Failed to start detection');
      }
    } catch (error) {
      toast.error('Error starting detection');
    }
  };

  const stopDetection = async (cameraId: string, usecaseId?: string) => {
    try {
      const response = await fetch(`/api/cameras/${cameraId}/assign-detection`, {
        method: 'PUT',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify({
          detection_type: usecaseId || 'none'
        })
      });

      const data = await response.json();
      if (data.status === 'success') {
        toast.success(usecaseId ? `${usecaseId} detection stopped` : 'All detections stopped');
        fetchCameras();
      } else {
        toast.error(data.message || 'Failed to stop detection');
      }
    } catch (error) {
      toast.error('Error stopping detection');
    }
  };

  const getUseCaseName = (usecaseId: string) => {
    const usecase = availableUseCases.find(uc => uc.usecase_id === usecaseId);
    return usecase ? usecase.name : usecaseId;
  };

  const getUseCaseBadgeColor = (usecaseId: string) => {
    const usecase = availableUseCases.find(uc => uc.usecase_id === usecaseId);
    if (!usecase) return 'bg-gray-100 text-gray-800';
    return usecase.is_default 
      ? 'bg-blue-100 text-blue-800' 
      : 'bg-purple-100 text-purple-800';
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center space-x-2">
        <Camera className="w-6 h-6" />
        <h2 className="text-2xl font-bold">Enhanced Camera Management</h2>
      </div>

      <div className="grid gap-4">
        {cameras.map((camera) => (
          <Card key={camera.id}>
            <CardContent className="p-4">
              <div className="flex justify-between items-start">
                <div className="space-y-3 flex-1">
                  <div className="flex items-center space-x-2">
                    <h3 className="font-semibold">{camera.name}</h3>
                    <Badge variant={camera.is_online ? 'default' : 'destructive'}>
                      {camera.is_online ? 'Online' : 'Offline'}
                    </Badge>
                    {camera.detection_active && (
                      <Badge variant="default" className="bg-green-100 text-green-800">
                        Detection Active
                      </Badge>
                    )}
                  </div>
                  
                  <p className="text-sm text-gray-600">Location: {camera.location}</p>
                  
                  {/* Assigned Use Cases */}
                  <div>
                    <Label className="text-xs font-medium text-gray-500">ASSIGNED USE CASES</Label>
                    <div className="flex flex-wrap gap-1 mt-1">
                      {camera.assigned_usecase.length > 0 ? (
                        camera.assigned_usecase.map((usecaseId) => (
                          <Badge 
                            key={usecaseId} 
                            variant="secondary"
                            className={getUseCaseBadgeColor(usecaseId)}
                          >
                            <Shield className="w-3 h-3 mr-1" />
                            {getUseCaseName(usecaseId)}
                          </Badge>
                        ))
                      ) : (
                        <span className="text-xs text-gray-400">No use cases assigned</span>
                      )}
                    </div>
                  </div>

                  {/* Active Use Cases */}
                  {camera.active_usecase.length > 0 && (
                    <div>
                      <Label className="text-xs font-medium text-gray-500">ACTIVE DETECTIONS</Label>
                      <div className="flex flex-wrap gap-1 mt-1">
                        {camera.active_usecase.map((usecaseId) => (
                          <Badge 
                            key={usecaseId} 
                            variant="default"
                            className="bg-green-100 text-green-800"
                          >
                            <Zap className="w-3 h-3 mr-1" />
                            {getUseCaseName(usecaseId)}
                          </Badge>
                        ))}
                      </div>
                    </div>
                  )}
                </div>

                <div className="flex flex-col space-y-2">
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => openAssignModal(camera)}
                  >
                    <Settings className="w-4 h-4 mr-2" />
                    Manage Use Cases
                  </Button>
                  
                  {camera.assigned_usecase.length > 0 && (
                    <>
                      {!camera.detection_active ? (
                        <Select onValueChange={(usecaseId) => startDetection(camera.id, usecaseId)}>
                          <SelectTrigger className="w-40">
                            <SelectValue placeholder="Start Detection" />
                          </SelectTrigger>
                          <SelectContent>
                            {camera.assigned_usecase.map((usecaseId) => (
                              <SelectItem key={usecaseId} value={usecaseId}>
                                <div className="flex items-center space-x-2">
                                  <Play className="w-3 h-3" />
                                  <span>{getUseCaseName(usecaseId)}</span>
                                </div>
                              </SelectItem>
                            ))}
                          </SelectContent>
                        </Select>
                      ) : (
                        <Button
                          variant="destructive"
                          size="sm"
                          onClick={() => stopDetection(camera.id)}
                        >
                          <Square className="w-4 h-4 mr-2" />
                          Stop All
                        </Button>
                      )}
                    </>
                  )}
                </div>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      {/* Use Case Assignment Modal */}
      <Dialog open={isAssignModalOpen} onOpenChange={setIsAssignModalOpen}>
        <DialogContent className="max-w-md">
          <DialogHeader>
            <DialogTitle>
              Manage Use Cases - {selectedCamera?.name}
            </DialogTitle>
          </DialogHeader>
          <div className="space-y-4">
            <div>
              <Label className="text-sm font-medium">Available Use Cases</Label>
              <div className="max-h-60 overflow-y-auto border rounded p-3 mt-2">
                {availableUseCases.map((usecase) => (
                  <div key={usecase.usecase_id} className="flex items-start space-x-2 py-2">
                    <Checkbox
                      id={usecase.usecase_id}
                      checked={selectedUseCases.includes(usecase.usecase_id)}
                      onCheckedChange={(checked) => {
                        if (checked) {
                          setSelectedUseCases(prev => [...prev, usecase.usecase_id]);
                        } else {
                          setSelectedUseCases(prev => prev.filter(id => id !== usecase.usecase_id));
                        }
                      }}
                    />
                    <div className="flex-1">
                      <Label htmlFor={usecase.usecase_id} className="text-sm font-medium">
                        {usecase.name}
                      </Label>
                      <p className="text-xs text-gray-500 mt-1">{usecase.description}</p>
                      <Badge 
                        variant="secondary" 
                        className={`mt-1 ${usecase.is_default ? 'bg-blue-100 text-blue-800' : 'bg-purple-100 text-purple-800'}`}
                      >
                        {usecase.is_default ? 'Default' : 'Custom'}
                      </Badge>
                    </div>
                  </div>
                ))}
              </div>
            </div>
            
            <div className="flex justify-end space-x-2">
              <Button 
                variant="outline" 
                onClick={() => setIsAssignModalOpen(false)}
              >
                Cancel
              </Button>
              <Button 
                onClick={handleAssignUseCases} 
                disabled={loading}
              >
                {loading ? 'Assigning...' : 'Assign Use Cases'}
              </Button>
            </div>
          </div>
        </DialogContent>
      </Dialog>
    </div>
  );
};

export default EnhancedCameraManagement;