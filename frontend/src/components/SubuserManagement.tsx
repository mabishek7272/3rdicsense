/**
 * Enhanced Subuser Management Component
 * Backend Reference: subuser_service.py, api_routes.py (Subuser Management Routes)
 */

import React, { useState, useEffect } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from './ui/card';
import { Button } from './ui/button';
import { Input } from './ui/input';
import { Label } from './ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from './ui/select';
import { Checkbox } from './ui/checkbox';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger } from './ui/dialog';
import { Badge } from './ui/badge';
import { Trash2, Edit, Plus, Users, Shield, Camera, MapPin, Zap } from 'lucide-react';
import { toast } from 'sonner';

interface Subuser {
  id: string;
  email: string;
  name: string;
  access_type: 'camera_based' | 'location_based' | 'usecase_based';
  permissions: {
    camera_ids: string[];
    locations: string[];
    usecase_ids: string[];
  };
  is_active: boolean;
  created_at: string;
}

interface Camera {
  id: string;
  name: string;
  location: string;
}

interface UseCase {
  usecase_id: string;
  name: string;
  is_default: boolean;
}

const SubuserManagement: React.FC = () => {
  const [subusers, setSubusers] = useState<Subuser[]>([]);
  const [cameras, setCameras] = useState<Camera[]>([]);
  const [useCases, setUseCases] = useState<UseCase[]>([]);
  const [locations, setLocations] = useState<string[]>([]);
  const [isCreateModalOpen, setIsCreateModalOpen] = useState(false);
  const [isEditModalOpen, setIsEditModalOpen] = useState(false);
  const [selectedSubuser, setSelectedSubuser] = useState<Subuser | null>(null);
  const [loading, setLoading] = useState(false);

  // Form state
  const [formData, setFormData] = useState({
    email: '',
    name: '',
    access_type: 'camera_based' as 'camera_based' | 'location_based' | 'usecase_based',
    camera_ids: [] as string[],
    locations: [] as string[],
    usecase_ids: [] as string[]
  });

  const currentUser = JSON.parse(localStorage.getItem('user') || '{}');
  const token = localStorage.getItem('token');

  useEffect(() => {
    fetchSubusers();
    fetchCameras();
    fetchUseCases();
    fetchLocations();
  }, []);

  const fetchSubusers = async () => {
    try {
      const response = await fetch(`/api/subusers/${currentUser.id}`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      const data = await response.json();
      if (data.success) {
        setSubusers(data.data);
      }
    } catch (error) {
      console.error('Error fetching subusers:', error);
    }
  };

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

  const fetchUseCases = async () => {
    try {
      const response = await fetch(`/api/usecases/available/${currentUser.id}`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      const data = await response.json();
      if (data.success) {
        setUseCases(data.data);
      }
    } catch (error) {
      console.error('Error fetching use cases:', error);
    }
  };

  const fetchLocations = async () => {
    try {
      const response = await fetch('/api/locations', {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      const data = await response.json();
      if (data.success) {
        setLocations(data.locations.map((loc: any) => loc.name));
      }
    } catch (error) {
      console.error('Error fetching locations:', error);
    }
  };

  const handleCreateSubuser = async () => {
    setLoading(true);
    try {
      const response = await fetch(`/api/subusers/create/${currentUser.id}`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify(formData)
      });

      const data = await response.json();
      if (data.success) {
        toast.success('Subuser created successfully');
        setIsCreateModalOpen(false);
        resetForm();
        fetchSubusers();
      } else {
        toast.error(data.error || 'Failed to create subuser');
      }
    } catch (error) {
      toast.error('Error creating subuser');
    } finally {
      setLoading(false);
    }
  };

  const handleUpdateSubuser = async () => {
    if (!selectedSubuser) return;
    
    setLoading(true);
    try {
      const response = await fetch(`/api/subusers/${selectedSubuser.id}/permissions`, {
        method: 'PUT',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify({
          camera_ids: formData.camera_ids,
          locations: formData.locations,
          usecase_ids: formData.usecase_ids
        })
      });

      const data = await response.json();
      if (data.success) {
        toast.success('Subuser permissions updated');
        setIsEditModalOpen(false);
        resetForm();
        fetchSubusers();
      } else {
        toast.error(data.error || 'Failed to update subuser');
      }
    } catch (error) {
      toast.error('Error updating subuser');
    } finally {
      setLoading(false);
    }
  };

  const handleDeleteSubuser = async (subuserId: string) => {
    if (!confirm('Are you sure you want to delete this subuser?')) return;

    try {
      const response = await fetch(`/api/subusers/${subuserId}`, {
        method: 'DELETE',
        headers: { 'Authorization': `Bearer ${token}` }
      });

      const data = await response.json();
      if (data.success) {
        toast.success('Subuser deleted successfully');
        fetchSubusers();
      } else {
        toast.error(data.error || 'Failed to delete subuser');
      }
    } catch (error) {
      toast.error('Error deleting subuser');
    }
  };

  const resetForm = () => {
    setFormData({
      email: '',
      name: '',
      access_type: 'camera_based' as 'camera_based' | 'location_based' | 'usecase_based',
      camera_ids: [],
      locations: [],
      usecase_ids: []
    });
    setSelectedSubuser(null);
  };

  const openEditModal = (subuser: Subuser) => {
    setSelectedSubuser(subuser);
    setFormData({
      email: subuser.email,
      name: subuser.name,
      access_type: subuser.access_type,
      camera_ids: subuser.permissions.camera_ids,
      locations: subuser.permissions.locations,
      usecase_ids: subuser.permissions.usecase_ids
    });
    setIsEditModalOpen(true);
  };

  const getAccessTypeIcon = (type: string) => {
    switch (type) {
      case 'camera_based': return <Camera className="w-4 h-4" />;
      case 'location_based': return <MapPin className="w-4 h-4" />;
      case 'usecase_based': return <Zap className="w-4 h-4" />;
      default: return <Shield className="w-4 h-4" />;
    }
  };

  const getAccessTypeColor = (type: string) => {
    switch (type) {
      case 'camera_based': return 'bg-blue-100 text-blue-800';
      case 'location_based': return 'bg-green-100 text-green-800';
      case 'usecase_based': return 'bg-purple-100 text-purple-800';
      default: return 'bg-gray-100 text-gray-800';
    }
  };

  const renderPermissionSelector = () => {
    switch (formData.access_type) {
      case 'camera_based':
        return (
          <div className="space-y-2">
            <Label>Select Cameras</Label>
            <div className="max-h-40 overflow-y-auto border rounded p-2">
              {cameras.map((camera) => (
                <div key={camera.id} className="flex items-center space-x-2 py-1">
                  <Checkbox
                    id={camera.id}
                    checked={formData.camera_ids.includes(camera.id)}
                    onCheckedChange={(checked) => {
                      if (checked) {
                        setFormData(prev => ({
                          ...prev,
                          camera_ids: [...prev.camera_ids, camera.id]
                        }));
                      } else {
                        setFormData(prev => ({
                          ...prev,
                          camera_ids: prev.camera_ids.filter(id => id !== camera.id)
                        }));
                      }
                    }}
                  />
                  <Label htmlFor={camera.id} className="text-sm">
                    {camera.name} ({camera.location})
                  </Label>
                </div>
              ))}
            </div>
          </div>
        );

      case 'location_based':
        return (
          <div className="space-y-2">
            <Label>Select Locations</Label>
            <div className="max-h-40 overflow-y-auto border rounded p-2">
              {locations.map((location) => (
                <div key={location} className="flex items-center space-x-2 py-1">
                  <Checkbox
                    id={location}
                    checked={formData.locations.includes(location)}
                    onCheckedChange={(checked) => {
                      if (checked) {
                        setFormData(prev => ({
                          ...prev,
                          locations: [...prev.locations, location]
                        }));
                      } else {
                        setFormData(prev => ({
                          ...prev,
                          locations: prev.locations.filter(loc => loc !== location)
                        }));
                      }
                    }}
                  />
                  <Label htmlFor={location} className="text-sm">{location}</Label>
                </div>
              ))}
            </div>
          </div>
        );

      case 'usecase_based':
        return (
          <div className="space-y-2">
            <Label>Select Use Cases</Label>
            <div className="max-h-40 overflow-y-auto border rounded p-2">
              {useCases.map((usecase) => (
                <div key={usecase.usecase_id} className="flex items-center space-x-2 py-1">
                  <Checkbox
                    id={usecase.usecase_id}
                    checked={formData.usecase_ids.includes(usecase.usecase_id)}
                    onCheckedChange={(checked) => {
                      if (checked) {
                        setFormData(prev => ({
                          ...prev,
                          usecase_ids: [...prev.usecase_ids, usecase.usecase_id]
                        }));
                      } else {
                        setFormData(prev => ({
                          ...prev,
                          usecase_ids: prev.usecase_ids.filter(id => id !== usecase.usecase_id)
                        }));
                      }
                    }}
                  />
                  <Label htmlFor={usecase.usecase_id} className="text-sm">
                    {usecase.name} {usecase.is_default && <Badge variant="secondary">Default</Badge>}
                  </Label>
                </div>
              ))}
            </div>
          </div>
        );

      default:
        return null;
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <div className="flex items-center space-x-2">
          <Users className="w-6 h-6" />
          <h2 className="text-2xl font-bold">Subuser Management</h2>
        </div>
        <Dialog open={isCreateModalOpen} onOpenChange={setIsCreateModalOpen}>
          <DialogTrigger asChild>
            <Button onClick={() => resetForm()}>
              <Plus className="w-4 h-4 mr-2" />
              Add Subuser
            </Button>
          </DialogTrigger>
          <DialogContent className="max-w-md">
            <DialogHeader>
              <DialogTitle>Create New Subuser</DialogTitle>
            </DialogHeader>
            <div className="space-y-4">
              <div>
                <Label htmlFor="email">Email</Label>
                <Input
                  id="email"
                  type="email"
                  value={formData.email}
                  onChange={(e) => setFormData(prev => ({ ...prev, email: e.target.value }))}
                  placeholder="subuser@example.com"
                />
              </div>
              <div>
                <Label htmlFor="name">Name</Label>
                <Input
                  id="name"
                  value={formData.name}
                  onChange={(e) => setFormData(prev => ({ ...prev, name: e.target.value }))}
                  placeholder="John Doe"
                />
              </div>
              <div>
                <Label>Access Type</Label>
                <Select
                  value={formData.access_type}
                  onValueChange={(value: any) => setFormData(prev => ({ 
                    ...prev, 
                    access_type: value,
                    camera_ids: [],
                    locations: [],
                    usecase_ids: []
                  }))}
                >
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="camera_based">Camera-Based Access</SelectItem>
                    <SelectItem value="location_based">Location-Based Access</SelectItem>
                    <SelectItem value="usecase_based">Use Case-Based Access</SelectItem>
                  </SelectContent>
                </Select>
              </div>
              {renderPermissionSelector()}
              <div className="flex justify-end space-x-2">
                <Button variant="outline" onClick={() => setIsCreateModalOpen(false)}>
                  Cancel
                </Button>
                <Button onClick={handleCreateSubuser} disabled={loading}>
                  {loading ? 'Creating...' : 'Create Subuser'}
                </Button>
              </div>
            </div>
          </DialogContent>
        </Dialog>
      </div>

      <div className="grid gap-4">
        {subusers.map((subuser) => (
          <Card key={subuser.id}>
            <CardContent className="p-4">
              <div className="flex justify-between items-start">
                <div className="space-y-2">
                  <div className="flex items-center space-x-2">
                    <h3 className="font-semibold">{subuser.name}</h3>
                    <Badge 
                      variant="secondary" 
                      className={getAccessTypeColor(subuser.access_type)}
                    >
                      <div className="flex items-center space-x-1">
                        {getAccessTypeIcon(subuser.access_type)}
                        <span>{subuser.access_type.replace('_', ' ')}</span>
                      </div>
                    </Badge>
                    {!subuser.is_active && (
                      <Badge variant="destructive">Inactive</Badge>
                    )}
                  </div>
                  <p className="text-sm text-gray-600">{subuser.email}</p>
                  <div className="text-xs text-gray-500">
                    Created: {new Date(subuser.created_at).toLocaleDateString()}
                  </div>
                  <div className="text-xs">
                    <strong>Permissions:</strong>
                    {subuser.access_type === 'camera_based' && (
                      <span> {subuser.permissions.camera_ids.length} cameras</span>
                    )}
                    {subuser.access_type === 'location_based' && (
                      <span> {subuser.permissions.locations.length} locations</span>
                    )}
                    {subuser.access_type === 'usecase_based' && (
                      <span> {subuser.permissions.usecase_ids.length} use cases</span>
                    )}
                  </div>
                </div>
                <div className="flex space-x-2">
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => openEditModal(subuser)}
                  >
                    <Edit className="w-4 h-4" />
                  </Button>
                  <Button
                    variant="destructive"
                    size="sm"
                    onClick={() => handleDeleteSubuser(subuser.id)}
                  >
                    <Trash2 className="w-4 h-4" />
                  </Button>
                </div>
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      {/* Edit Modal */}
      <Dialog open={isEditModalOpen} onOpenChange={setIsEditModalOpen}>
        <DialogContent className="max-w-md">
          <DialogHeader>
            <DialogTitle>Edit Subuser Permissions</DialogTitle>
          </DialogHeader>
          <div className="space-y-4">
            <div>
              <Label>Email</Label>
              <Input value={formData.email} disabled />
            </div>
            <div>
              <Label>Access Type</Label>
              <Input value={formData.access_type.replace('_', ' ')} disabled />
            </div>
            {renderPermissionSelector()}
            <div className="flex justify-end space-x-2">
              <Button variant="outline" onClick={() => setIsEditModalOpen(false)}>
                Cancel
              </Button>
              <Button onClick={handleUpdateSubuser} disabled={loading}>
                {loading ? 'Updating...' : 'Update Permissions'}
              </Button>
            </div>
          </div>
        </DialogContent>
      </Dialog>
    </div>
  );
};

export default SubuserManagement;