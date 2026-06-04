import React, { useState, useEffect } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from './ui/card';
import { Button } from './ui/button';
import { Badge } from './ui/badge';
import { Input } from './ui/input';
import { Label } from './ui/label';
import { Textarea } from './ui/textarea';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from './ui/select';
import { Checkbox } from './ui/checkbox';
import {
  Users, MapPin, Camera, Plus, Edit, Trash2, UserPlus, Search,
  Check, X, Building, Key, Shield, Bell, Eye, Settings
} from 'lucide-react';

interface EnhancedManagementProps {
  darkMode?: boolean;
}

interface Location {
  id: string;
  name: string;
  description: string;
  address: string;
  cameraCount: number;
  createdAt: string;
}

interface SubUser {
  id: string;
  username: string;
  profile: {
    name: string;
    phone: string;
  };
  permissions: {
    cameras: {
      canView: boolean;
      canAdd: boolean;
      canModify: boolean;
      canDelete: boolean;
    };
    alerts: {
      canViewLive: boolean;
      canViewHistory: boolean;
      receivePushNotifications: boolean;
    };
  };
  accessLevel: 'location' | 'camera';
  allowedLocationIds: string[];
  allowedCameraIds: string[];
  isActive: boolean;
  lastLogin?: string;
  createdAt: string;
}

export function EnhancedManagement({ darkMode = false }: EnhancedManagementProps) {
  const [activeTab, setActiveTab] = useState('locations');
  const [loading, setLoading] = useState(false);
  
  // Overview data
  const [overview, setOverview] = useState({
    subusers: 0,
    locations: 0,
    cameras: 0,
    pendingRequests: 0
  });

  // Locations state
  const [locations, setLocations] = useState<Location[]>([]);
  const [showLocationModal, setShowLocationModal] = useState(false);
  const [newLocation, setNewLocation] = useState({
    name: '',
    description: '',
    address: ''
  });

  // Subusers state
  const [subUsers, setSubUsers] = useState<SubUser[]>([]);
  const [showSubUserModal, setShowSubUserModal] = useState(false);
  const [newSubUser, setNewSubUser] = useState({
    username: '',
    password: '',
    profile: {
      name: '',
      phone: ''
    },
    permissions: {
      cameras: {
        canView: false,
        canAdd: false,
        canModify: false,
        canDelete: false
      },
      alerts: {
        canViewLive: false,
        canViewHistory: false,
        receivePushNotifications: false
      }
    },
    accessLevel: 'location' as 'location' | 'camera',
    allowedLocationIds: [] as string[],
    allowedCameraIds: [] as string[]
  });

  // Available cameras for assignment
  const [availableCameras, setAvailableCameras] = useState<any[]>([]);

  // Camera assignment state
  const [selectedCameras, setSelectedCameras] = useState<string[]>([]);
  const [showLocationAssignment, setShowLocationAssignment] = useState(false);
  const [selectedLocationId, setSelectedLocationId] = useState<string>('');

  // Fetch functions
  const fetchOverview = async () => {
    try {
      const token = localStorage.getItem('csense_auth_token');
      const response = await fetch('/api/management/overview', {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      if (response.ok) {
        const data = await response.json();
        setOverview(data);
      }
    } catch (error) {
      console.error('Failed to fetch overview:', error);
    }
  };

  const fetchLocations = async () => {
    try {
      setLoading(true);
      const token = localStorage.getItem('csense_auth_token');
      const response = await fetch('/api/management/locations', {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      if (response.ok) {
        const data = await response.json();
        setLocations(data);
      }
    } catch (error) {
      console.error('Failed to fetch locations:', error);
    } finally {
      setLoading(false);
    }
  };

  const fetchSubUsers = async () => {
    try {
      setLoading(true);
      const token = localStorage.getItem('csense_auth_token');
      const response = await fetch('/api/management/subusers', {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      if (response.ok) {
        const data = await response.json();
        setSubUsers(data);
      }
    } catch (error) {
      console.error('Failed to fetch subusers:', error);
    } finally {
      setLoading(false);
    }
  };

  const fetchCameras = async () => {
    try {
      const token = localStorage.getItem('csense_auth_token');
      const response = await fetch('/api/cameras', {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      if (response.ok) {
        const data = await response.json();
        setAvailableCameras(data.cameras || []);
      }
    } catch (error) {
      console.error('Failed to fetch cameras:', error);
    }
  };

  useEffect(() => {
    fetchOverview();
    fetchLocations();
    fetchSubUsers();
    fetchCameras();
  }, []);

  // Location management functions
  const handleCreateLocation = async () => {
    try {
      const token = localStorage.getItem('csense_auth_token');
      const response = await fetch('/api/management/locations', {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify(newLocation)
      });

      if (response.ok) {
        setShowLocationModal(false);
        setNewLocation({ name: '', description: '', address: '' });
        fetchLocations();
        fetchOverview();
      }
    } catch (error) {
      console.error('Failed to create location:', error);
    }
  };

  // Subuser management functions
  const handleCreateSubUser = async () => {
    try {
      const token = localStorage.getItem('csense_auth_token');
      const response = await fetch('/api/management/subusers', {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify(newSubUser)
      });

      if (response.ok) {
        setShowSubUserModal(false);
        resetSubUserForm();
        fetchSubUsers();
        fetchOverview();
      }
    } catch (error) {
      console.error('Failed to create subuser:', error);
    }
  };

  const resetSubUserForm = () => {
    setNewSubUser({
      username: '',
      password: '',
      profile: { name: '', phone: '' },
      permissions: {
        cameras: { canView: false, canAdd: false, canModify: false, canDelete: false },
        alerts: { canViewLive: false, canViewHistory: false, receivePushNotifications: false }
      },
      accessLevel: 'location',
      allowedLocationIds: [],
      allowedCameraIds: []
    });
  };

  // Camera assignment functions
  const handleBulkLocationAssignment = async () => {
    if (!selectedCameras.length || !selectedLocationId) return;

    try {
      const token = localStorage.getItem('csense_auth_token');
      const response = await fetch('/api/management/cameras/assign-location', {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          camera_ids: selectedCameras,
          location_id: selectedLocationId
        })
      });

      if (response.ok) {
        setShowLocationAssignment(false);
        setSelectedCameras([]);
        setSelectedLocationId('');
        fetchCameras();
      }
    } catch (error) {
      console.error('Failed to assign location:', error);
    }
  };

  return (
    <div className={`p-4 md:p-6 space-y-6 ${darkMode ? 'bg-gray-950' : 'bg-white'} min-h-screen`}>
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className={`${darkMode ? 'text-white' : 'text-gray-900'} text-2xl font-bold mb-2`}>
            Multi-Tenant Management
          </h1>
          <p className={`${darkMode ? 'text-gray-400' : 'text-gray-600'}`}>
            Manage locations, cameras, and subusers with granular permissions
          </p>
        </div>
      </div>

      {/* Overview Cards */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <Card className={`${darkMode ? 'bg-gray-900 border-gray-800' : 'bg-white border-gray-200'}`}>
          <CardContent className="p-4 text-center">
            <div className="flex items-center justify-center mb-2">
              <Users className={`h-8 w-8 ${darkMode ? 'text-blue-400' : 'text-blue-600'}`} />
            </div>
            <div className={`text-2xl font-bold ${darkMode ? 'text-white' : 'text-gray-900'}`}>
              {overview.subusers}
            </div>
            <div className={`text-sm ${darkMode ? 'text-gray-400' : 'text-gray-600'}`}>
              Sub Users
            </div>
          </CardContent>
        </Card>

        <Card className={`${darkMode ? 'bg-gray-900 border-gray-800' : 'bg-white border-gray-200'}`}>
          <CardContent className="p-4 text-center">
            <div className="flex items-center justify-center mb-2">
              <MapPin className={`h-8 w-8 ${darkMode ? 'text-green-400' : 'text-green-600'}`} />
            </div>
            <div className={`text-2xl font-bold ${darkMode ? 'text-white' : 'text-gray-900'}`}>
              {overview.locations}
            </div>
            <div className={`text-sm ${darkMode ? 'text-gray-400' : 'text-gray-600'}`}>
              Locations
            </div>
          </CardContent>
        </Card>

        <Card className={`${darkMode ? 'bg-gray-900 border-gray-800' : 'bg-white border-gray-200'}`}>
          <CardContent className="p-4 text-center">
            <div className="flex items-center justify-center mb-2">
              <Camera className={`h-8 w-8 ${darkMode ? 'text-purple-400' : 'text-purple-600'}`} />
            </div>
            <div className={`text-2xl font-bold ${darkMode ? 'text-white' : 'text-gray-900'}`}>
              {overview.cameras}
            </div>
            <div className={`text-sm ${darkMode ? 'text-gray-400' : 'text-gray-600'}`}>
              Cameras
            </div>
          </CardContent>
        </Card>

        <Card className={`${darkMode ? 'bg-gray-900 border-gray-800' : 'bg-white border-gray-200'}`}>
          <CardContent className="p-4 text-center">
            <div className="flex items-center justify-center mb-2">
              <Bell className={`h-8 w-8 ${darkMode ? 'text-orange-400' : 'text-orange-600'}`} />
            </div>
            <div className={`text-2xl font-bold ${darkMode ? 'text-white' : 'text-gray-900'}`}>
              {overview.pendingRequests}
            </div>
            <div className={`text-sm ${darkMode ? 'text-gray-400' : 'text-gray-600'}`}>
              Pending Requests
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Tab Navigation */}
      <div className="flex space-x-1 bg-gray-100 dark:bg-gray-800 p-1 rounded-lg">
        {[
          { id: 'locations', label: 'Locations', icon: MapPin },
          { id: 'cameras', label: 'Cameras', icon: Camera },
          { id: 'subusers', label: 'Sub Users', icon: Users }
        ].map((tab) => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            className={`flex items-center gap-2 px-4 py-2 rounded-md transition-colors ${
              activeTab === tab.id
                ? 'bg-white dark:bg-gray-700 text-blue-600 dark:text-blue-400 shadow-sm'
                : 'text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-white'
            }`}
          >
            <tab.icon className="h-4 w-4" />
            <span>{tab.label}</span>
          </button>
        ))}
      </div>

      {/* Locations Tab */}
      {activeTab === 'locations' && (
        <Card className={`${darkMode ? 'bg-gray-900 border-gray-800' : 'bg-white border-gray-200'}`}>
          <CardHeader>
            <div className="flex items-center justify-between">
              <CardTitle className={`${darkMode ? 'text-white' : 'text-gray-900'}`}>
                Locations
              </CardTitle>
              <Button
                onClick={() => setShowLocationModal(true)}
                className="bg-blue-600 hover:bg-blue-700"
              >
                <Plus className="h-4 w-4 mr-2" />
                Add Location
              </Button>
            </div>
          </CardHeader>
          <CardContent>
            {loading ? (
              <div className="text-center py-8">
                <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600 mx-auto"></div>
                <p className={`mt-2 ${darkMode ? 'text-gray-400' : 'text-gray-600'}`}>Loading locations...</p>
              </div>
            ) : locations.length === 0 ? (
              <div className="text-center py-8">
                <MapPin className={`h-12 w-12 ${darkMode ? 'text-gray-600' : 'text-gray-400'} mx-auto mb-4`} />
                <p className={`${darkMode ? 'text-gray-400' : 'text-gray-600'}`}>No locations found</p>
              </div>
            ) : (
              <div className="space-y-4">
                {locations.map((location) => (
                  <div
                    key={location.id}
                    className={`p-4 border rounded-lg ${darkMode ? 'border-gray-700 bg-gray-800/50' : 'border-gray-200 bg-gray-50'}`}
                  >
                    <div className="flex items-center justify-between">
                      <div className="flex-1">
                        <h3 className={`font-semibold ${darkMode ? 'text-white' : 'text-gray-900'}`}>
                          {location.name}
                        </h3>
                        <p className={`text-sm ${darkMode ? 'text-gray-400' : 'text-gray-600'} mt-1`}>
                          {location.description}
                        </p>
                        {location.address && (
                          <p className={`text-sm ${darkMode ? 'text-gray-500' : 'text-gray-500'} mt-1`}>
                            📍 {location.address}
                          </p>
                        )}
                        <div className="flex items-center gap-4 mt-2">
                          <Badge variant="outline" className="text-xs">
                            {location.cameraCount} cameras
                          </Badge>
                        </div>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {/* Cameras Tab */}
      {activeTab === 'cameras' && (
        <Card className={`${darkMode ? 'bg-gray-900 border-gray-800' : 'bg-white border-gray-200'}`}>
          <CardHeader>
            <div className="flex items-center justify-between">
              <CardTitle className={`${darkMode ? 'text-white' : 'text-gray-900'}`}>
                Camera Management
              </CardTitle>
              {selectedCameras.length > 0 && (
                <div className="flex items-center gap-2">
                  <Badge variant="secondary">
                    {selectedCameras.length} selected
                  </Badge>
                  <Button
                    onClick={() => setShowLocationAssignment(true)}
                    className="bg-blue-600 hover:bg-blue-700"
                  >
                    <MapPin className="h-4 w-4 mr-2" />
                    Assign Location
                  </Button>
                </div>
              )}
            </div>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {availableCameras.map((camera) => (
                <Card key={camera.id || camera._id} className={`${darkMode ? 'bg-gray-800 border-gray-700' : 'bg-white border-gray-200'}`}>
                  <CardHeader className="pb-3">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        <Checkbox
                          checked={selectedCameras.includes(camera.id || camera._id)}
                          onCheckedChange={(checked) => {
                            const cameraId = camera.id || camera._id;
                            if (checked) {
                              setSelectedCameras([...selectedCameras, cameraId]);
                            } else {
                              setSelectedCameras(selectedCameras.filter(id => id !== cameraId));
                            }
                          }}
                        />
                        <Camera className={`h-5 w-5 ${darkMode ? 'text-blue-400' : 'text-blue-600'}`} />
                      </div>
                      <Badge variant={camera.is_active ? "default" : "secondary"}>
                        {camera.is_active ? "Online" : "Offline"}
                      </Badge>
                    </div>
                    <CardTitle className={`text-sm ${darkMode ? 'text-white' : 'text-gray-900'}`}>
                      {camera.name}
                    </CardTitle>
                  </CardHeader>
                  <CardContent className="space-y-3">
                    <div className="flex items-center gap-2 text-sm">
                      <MapPin className="h-4 w-4 text-gray-400" />
                      <span className={`${darkMode ? 'text-gray-300' : 'text-gray-600'}`}>
                        {camera.location || 'No location assigned'}
                      </span>
                    </div>
                    
                    <div className="flex items-center gap-2">
                      <Badge variant="outline" className="text-xs">
                        {camera.assigned_usecase || 'No usecase'}
                      </Badge>
                      {camera.detection_active && (
                        <Badge variant="default" className="text-xs bg-green-600">
                          Detecting
                        </Badge>
                      )}
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      {/* Subusers Tab */}
      {activeTab === 'subusers' && (
        <Card className={`${darkMode ? 'bg-gray-900 border-gray-800' : 'bg-white border-gray-200'}`}>
          <CardHeader>
            <div className="flex items-center justify-between">
              <CardTitle className={`${darkMode ? 'text-white' : 'text-gray-900'}`}>
                Sub Users
              </CardTitle>
              <Button
                onClick={() => setShowSubUserModal(true)}
                className="bg-blue-600 hover:bg-blue-700"
              >
                <UserPlus className="h-4 w-4 mr-2" />
                Create Sub User
              </Button>
            </div>
          </CardHeader>
          <CardContent>
            {loading ? (
              <div className="text-center py-8">
                <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600 mx-auto"></div>
                <p className={`mt-2 ${darkMode ? 'text-gray-400' : 'text-gray-600'}`}>Loading sub users...</p>
              </div>
            ) : subUsers.length === 0 ? (
              <div className="text-center py-8">
                <Users className={`h-12 w-12 ${darkMode ? 'text-gray-600' : 'text-gray-400'} mx-auto mb-4`} />
                <p className={`${darkMode ? 'text-gray-400' : 'text-gray-600'}`}>No sub users found</p>
              </div>
            ) : (
              <div className="space-y-4">
                {subUsers.map((subUser) => (
                  <div
                    key={subUser.id}
                    className={`p-4 border rounded-lg ${darkMode ? 'border-gray-700 bg-gray-800/50' : 'border-gray-200 bg-gray-50'}`}
                  >
                    <div className="flex items-center justify-between">
                      <div className="flex-1">
                        <div className="flex items-center gap-3 mb-2">
                          <h3 className={`font-semibold ${darkMode ? 'text-white' : 'text-gray-900'}`}>
                            {subUser.profile.name}
                          </h3>
                          <Badge variant={subUser.isActive ? "default" : "secondary"}>
                            {subUser.isActive ? "Active" : "Inactive"}
                          </Badge>
                        </div>
                        <p className={`text-sm ${darkMode ? 'text-gray-400' : 'text-gray-600'}`}>
                          {subUser.username}
                        </p>
                        <div className="flex items-center gap-2 mt-2">
                          <Badge variant="outline" className="text-xs">
                            {subUser.permissions.cameras.canView ? "Camera View" : "No Camera Access"}
                          </Badge>
                          <Badge variant="outline" className="text-xs">
                            {subUser.permissions.alerts.canViewLive ? "Live Alerts" : "No Alert Access"}
                          </Badge>
                          <Badge variant="outline" className="text-xs">
                            {subUser.accessLevel === 'location' ? "Location Level" : "Camera Level"}
                          </Badge>
                        </div>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {/* Location Modal */}
      {showLocationModal && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className={`${darkMode ? 'bg-gray-900' : 'bg-white'} rounded-lg p-6 w-full max-w-md mx-4`}>
            <h2 className={`text-lg font-semibold ${darkMode ? 'text-white' : 'text-gray-900'} mb-4`}>
              Add New Location
            </h2>
            <div className="space-y-4">
              <div>
                <Label className={`${darkMode ? 'text-white' : 'text-gray-700'}`}>Name</Label>
                <Input
                  value={newLocation.name}
                  onChange={(e) => setNewLocation({ ...newLocation, name: e.target.value })}
                  placeholder="Enter location name"
                  className={`${darkMode ? 'bg-gray-800 border-gray-700 text-white' : 'bg-white border-gray-300'}`}
                />
              </div>
              <div>
                <Label className={`${darkMode ? 'text-white' : 'text-gray-700'}`}>Description</Label>
                <Textarea
                  value={newLocation.description}
                  onChange={(e) => setNewLocation({ ...newLocation, description: e.target.value })}
                  placeholder="Enter location description"
                  className={`${darkMode ? 'bg-gray-800 border-gray-700 text-white' : 'bg-white border-gray-300'}`}
                />
              </div>
              <div>
                <Label className={`${darkMode ? 'text-white' : 'text-gray-700'}`}>Address</Label>
                <Input
                  value={newLocation.address}
                  onChange={(e) => setNewLocation({ ...newLocation, address: e.target.value })}
                  placeholder="Enter location address"
                  className={`${darkMode ? 'bg-gray-800 border-gray-700 text-white' : 'bg-white border-gray-300'}`}
                />
              </div>
            </div>
            <div className="flex justify-end gap-2 mt-6">
              <Button
                variant="outline"
                onClick={() => {
                  setShowLocationModal(false);
                  setNewLocation({ name: '', description: '', address: '' });
                }}
              >
                Cancel
              </Button>
              <Button
                onClick={handleCreateLocation}
                disabled={!newLocation.name}
                className="bg-blue-600 hover:bg-blue-700"
              >
                Create Location
              </Button>
            </div>
          </div>
        </div>
      )}

      {/* Location Assignment Modal */}
      {showLocationAssignment && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className={`${darkMode ? 'bg-gray-900' : 'bg-white'} rounded-lg p-6 w-full max-w-md mx-4`}>
            <h3 className={`text-lg font-semibold ${darkMode ? 'text-white' : 'text-gray-900'} mb-4`}>
              Assign Location to {selectedCameras.length} Camera(s)
            </h3>
            
            <div className="space-y-4">
              <Select value={selectedLocationId} onValueChange={setSelectedLocationId}>
                <SelectTrigger className={`${darkMode ? 'bg-gray-800 border-gray-700 text-white' : 'bg-white border-gray-300'}`}>
                  <SelectValue placeholder="Select location..." />
                </SelectTrigger>
                <SelectContent>
                  {locations.map((location) => (
                    <SelectItem key={location.id} value={location.id}>
                      <div className="flex items-center justify-between w-full">
                        <span>{location.name}</span>
                        <span className="text-xs text-gray-500 ml-2">
                          {location.cameraCount} cameras
                        </span>
                      </div>
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            <div className="flex justify-end gap-2 mt-6">
              <Button
                variant="outline"
                onClick={() => {
                  setShowLocationAssignment(false);
                  setSelectedLocationId('');
                }}
              >
                Cancel
              </Button>
              <Button
                onClick={handleBulkLocationAssignment}
                disabled={!selectedLocationId}
                className="bg-blue-600 hover:bg-blue-700"
              >
                Assign Location
              </Button>
            </div>
          </div>
        </div>
      )}

      {/* SubUser Modal */}
      {showSubUserModal && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 overflow-y-auto">
          <div className={`${darkMode ? 'bg-gray-900' : 'bg-white'} rounded-lg p-6 w-full max-w-2xl mx-4 my-8`}>
            <h2 className={`text-lg font-semibold ${darkMode ? 'text-white' : 'text-gray-900'} mb-4`}>
              Create New Sub User
            </h2>
            
            <div className="space-y-6 max-h-96 overflow-y-auto">
              {/* Basic Info */}
              <div className="space-y-4">
                <h3 className={`font-medium ${darkMode ? 'text-white' : 'text-gray-900'}`}>Basic Information</h3>
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <Label className={`${darkMode ? 'text-white' : 'text-gray-700'}`}>Username</Label>
                    <Input
                      value={newSubUser.username}
                      onChange={(e) => setNewSubUser({ ...newSubUser, username: e.target.value })}
                      placeholder="Enter username (will be formatted)"
                      className={`${darkMode ? 'bg-gray-800 border-gray-700 text-white' : 'bg-white border-gray-300'}`}
                    />
                  </div>
                  <div>
                    <Label className={`${darkMode ? 'text-white' : 'text-gray-700'}`}>Password</Label>
                    <Input
                      type="password"
                      value={newSubUser.password}
                      onChange={(e) => setNewSubUser({ ...newSubUser, password: e.target.value })}
                      placeholder="Enter password"
                      className={`${darkMode ? 'bg-gray-800 border-gray-700 text-white' : 'bg-white border-gray-300'}`}
                    />
                  </div>
                </div>
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <Label className={`${darkMode ? 'text-white' : 'text-gray-700'}`}>Full Name</Label>
                    <Input
                      value={newSubUser.profile.name}
                      onChange={(e) => setNewSubUser({ 
                        ...newSubUser, 
                        profile: { ...newSubUser.profile, name: e.target.value }
                      })}
                      placeholder="Enter full name"
                      className={`${darkMode ? 'bg-gray-800 border-gray-700 text-white' : 'bg-white border-gray-300'}`}
                    />
                  </div>
                  <div>
                    <Label className={`${darkMode ? 'text-white' : 'text-gray-700'}`}>Phone</Label>
                    <Input
                      value={newSubUser.profile.phone}
                      onChange={(e) => setNewSubUser({ 
                        ...newSubUser, 
                        profile: { ...newSubUser.profile, phone: e.target.value }
                      })}
                      placeholder="Enter phone number"
                      className={`${darkMode ? 'bg-gray-800 border-gray-700 text-white' : 'bg-white border-gray-300'}`}
                    />
                  </div>
                </div>
              </div>

              {/* Permissions */}
              <div className="space-y-4">
                <h3 className={`font-medium ${darkMode ? 'text-white' : 'text-gray-900'}`}>Permissions</h3>
                <div className="grid grid-cols-2 gap-6">
                  <div>
                    <h5 className={`font-medium ${darkMode ? 'text-white' : 'text-gray-900'} mb-3`}>
                      Camera Permissions
                    </h5>
                    <div className="space-y-2">
                      {Object.entries(newSubUser.permissions.cameras).map(([key, value]) => (
                        <div key={key} className="flex items-center space-x-2">
                          <Checkbox
                            checked={value}
                            onCheckedChange={(checked) => setNewSubUser({
                              ...newSubUser,
                              permissions: {
                                ...newSubUser.permissions,
                                cameras: { ...newSubUser.permissions.cameras, [key]: !!checked }
                              }
                            })}
                          />
                          <span className={`text-sm ${darkMode ? 'text-white' : 'text-gray-700'}`}>
                            {key.replace(/([A-Z])/g, ' $1').replace(/^./, str => str.toUpperCase())}
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>

                  <div>
                    <h5 className={`font-medium ${darkMode ? 'text-white' : 'text-gray-900'} mb-3`}>
                      Alert Permissions
                    </h5>
                    <div className="space-y-2">
                      {Object.entries(newSubUser.permissions.alerts).map(([key, value]) => (
                        <div key={key} className="flex items-center space-x-2">
                          <Checkbox
                            checked={value}
                            onCheckedChange={(checked) => setNewSubUser({
                              ...newSubUser,
                              permissions: {
                                ...newSubUser.permissions,
                                alerts: { ...newSubUser.permissions.alerts, [key]: !!checked }
                              }
                            })}
                          />
                          <span className={`text-sm ${darkMode ? 'text-white' : 'text-gray-700'}`}>
                            {key.replace(/([A-Z])/g, ' $1').replace(/^./, str => str.toUpperCase())}
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              </div>

              {/* Access Level */}
              <div className="space-y-4">
                <h3 className={`font-medium ${darkMode ? 'text-white' : 'text-gray-900'}`}>Access Level</h3>
                <Select
                  value={newSubUser.accessLevel}
                  onValueChange={(value: 'location' | 'camera') => setNewSubUser({ ...newSubUser, accessLevel: value })}
                >
                  <SelectTrigger className={`${darkMode ? 'bg-gray-800 border-gray-700 text-white' : 'bg-white border-gray-300'}`}>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="location">Location Level Access</SelectItem>
                    <SelectItem value="camera">Camera Level Access</SelectItem>
                  </SelectContent>
                </Select>
              </div>

              {/* Location/Camera Selection */}
              {newSubUser.accessLevel === 'location' ? (
                <div className="space-y-4">
                  <h3 className={`font-medium ${darkMode ? 'text-white' : 'text-gray-900'}`}>Select Locations</h3>
                  <div className="space-y-2 max-h-32 overflow-y-auto">
                    {locations.map((location) => (
                      <div key={location.id} className="flex items-center space-x-2">
                        <Checkbox
                          id={`location-${location.id}`}
                          checked={newSubUser.allowedLocationIds.includes(location.id)}
                          onCheckedChange={(checked) => {
                            if (checked) {
                              setNewSubUser({
                                ...newSubUser,
                                allowedLocationIds: [...newSubUser.allowedLocationIds, location.id]
                              });
                            } else {
                              setNewSubUser({
                                ...newSubUser,
                                allowedLocationIds: newSubUser.allowedLocationIds.filter(id => id !== location.id)
                              });
                            }
                          }}
                        />
                        <Label htmlFor={`location-${location.id}`} className={`${darkMode ? 'text-white' : 'text-gray-700'}`}>
                          {location.name} ({location.cameraCount} cameras)
                        </Label>
                      </div>
                    ))}
                  </div>
                </div>
              ) : (
                <div className="space-y-4">
                  <h3 className={`font-medium ${darkMode ? 'text-white' : 'text-gray-900'}`}>Select Cameras</h3>
                  <div className="space-y-2 max-h-32 overflow-y-auto">
                    {availableCameras.map((camera) => (
                      <div key={camera._id} className="flex items-center space-x-2">
                        <Checkbox
                          id={`camera-${camera._id}`}
                          checked={newSubUser.allowedCameraIds.includes(camera._id)}
                          onCheckedChange={(checked) => {
                            if (checked) {
                              setNewSubUser({
                                ...newSubUser,
                                allowedCameraIds: [...newSubUser.allowedCameraIds, camera._id]
                              });
                            } else {
                              setNewSubUser({
                                ...newSubUser,
                                allowedCameraIds: newSubUser.allowedCameraIds.filter(id => id !== camera._id)
                              });
                            }
                          }}
                        />
                        <Label htmlFor={`camera-${camera._id}`} className={`${darkMode ? 'text-white' : 'text-gray-700'}`}>
                          {camera.name}
                        </Label>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>

            <div className="flex justify-end gap-2 mt-6">
              <Button
                variant="outline"
                onClick={() => {
                  setShowSubUserModal(false);
                  resetSubUserForm();
                }}
              >
                Cancel
              </Button>
              <Button
                onClick={handleCreateSubUser}
                disabled={!newSubUser.username || !newSubUser.profile.name}
                className="bg-blue-600 hover:bg-blue-700"
              >
                Create Sub User
              </Button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}