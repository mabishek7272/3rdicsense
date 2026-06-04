import React, { useState, useEffect } from 'react';

// Simple replacements for missing UI components
const Card = ({ children, className = '' }: { children: React.ReactNode; className?: string }) => (
  <div className={`bg-white shadow rounded-lg ${className}`}>{children}</div>
);
const CardHeader = ({ children }: { children: React.ReactNode }) => (
  <div className="px-6 py-4 border-b border-gray-200">{children}</div>
);
const CardTitle = ({ children, className = '' }: { children: React.ReactNode; className?: string }) => (
  <h3 className={`text-lg font-medium text-gray-900 ${className}`}>{children}</h3>
);
const CardContent = ({ children, className = '' }: { children: React.ReactNode; className?: string }) => (
  <div className={`px-6 py-4 ${className}`}>{children}</div>
);
const Button = ({ children, onClick, className = '', variant = 'default', size = 'default', ...props }: any) => (
  <button onClick={onClick} className={`px-4 py-2 rounded-md font-medium ${variant === 'outline' ? 'border border-gray-300 bg-white text-gray-700 hover:bg-gray-50' : 'bg-blue-600 text-white hover:bg-blue-700'} ${size === 'sm' ? 'px-2 py-1 text-sm' : ''} ${className}`} {...props}>{children}</button>
);
const Input = ({ className = '', ...props }: any) => (
  <input className={`block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500 sm:text-sm ${className}`} {...props} />
);
const Badge = ({ children, className = '', variant = 'default' }: any) => (
  <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${variant === 'outline' ? 'border border-gray-300 text-gray-700' : variant === 'secondary' ? 'bg-gray-100 text-gray-800' : 'bg-gray-100 text-gray-800'} ${className}`}>{children}</span>
);

// Simple icon replacements
const Users = ({ className }: { className?: string }) => <span className={className}>👥</span>;
const Camera = ({ className }: { className?: string }) => <span className={className}>📷</span>;
const Plus = ({ className }: { className?: string }) => <span className={className}>➕</span>;
const Edit = ({ className }: { className?: string }) => <span className={className}>✏️</span>;
const Trash2 = ({ className }: { className?: string }) => <span className={className}>🗑️</span>;
const Search = ({ className }: { className?: string }) => <span className={className}>🔍</span>;
const MapPin = ({ className }: { className?: string }) => <span className={className}>📍</span>;
const Settings = ({ className }: { className?: string }) => <span className={className}>⚙️</span>;

interface Device {
  id: string;
  name: string;
  type: string;
  status: 'online' | 'offline' | 'maintenance';
  location: string;
  userId: string;
  userEmail: string;
  userName: string;
  lastSeen: string;
  groupId?: string;
}

interface DeviceGroup {
  id: string;
  name: string;
  description: string;
  userId: string;
  userEmail: string;
  userName: string;
  deviceCount: number;
  devices: Device[];
  createdAt: string;
}

interface DeviceGroupingProps {
  onAddGroup: (group: Omit<DeviceGroup, 'id' | 'createdAt'>) => void;
  onUpdateGroup: (groupId: string, updates: Partial<DeviceGroup>) => void;
  onDeleteGroup: (groupId: string) => void;
}

export function DeviceGrouping({ onAddGroup, onUpdateGroup, onDeleteGroup }: DeviceGroupingProps) {
  const [groups, setGroups] = useState<DeviceGroup[]>([]);
  const [ungroupedDevices, setUngroupedDevices] = useState<Device[]>([]);
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedUser, setSelectedUser] = useState<string>('all');
  const [showAddGroup, setShowAddGroup] = useState(false);
  const [editingGroup, setEditingGroup] = useState<DeviceGroup | null>(null);

  // Mock data - replace with actual API calls
  useEffect(() => {
    const mockGroups: DeviceGroup[] = [
      {
        id: '1',
        name: 'Office Building A',
        description: 'Main office building cameras and sensors',
        userId: 'user1',
        userEmail: 'john@company.com',
        userName: 'John Smith',
        deviceCount: 5,
        devices: [
          {
            id: 'cam1',
            name: 'Entrance Camera',
            type: 'IP Camera',
            status: 'online',
            location: 'Main Entrance',
            userId: 'user1',
            userEmail: 'john@company.com',
            userName: 'John Smith',
            lastSeen: '2024-01-15T10:30:00Z',
            groupId: '1'
          },
          {
            id: 'cam2',
            name: 'Lobby Camera',
            type: 'PTZ Camera',
            status: 'online',
            location: 'Lobby',
            userId: 'user1',
            userEmail: 'john@company.com',
            userName: 'John Smith',
            lastSeen: '2024-01-15T10:25:00Z',
            groupId: '1'
          }
        ],
        createdAt: '2024-01-10T08:00:00Z'
      },
      {
        id: '2',
        name: 'Warehouse Security',
        description: 'Warehouse and loading dock monitoring',
        userId: 'user2',
        userEmail: 'sarah@company.com',
        userName: 'Sarah Johnson',
        deviceCount: 3,
        devices: [
          {
            id: 'cam3',
            name: 'Loading Dock Camera',
            type: 'IP Camera',
            status: 'offline',
            location: 'Loading Dock',
            userId: 'user2',
            userEmail: 'sarah@company.com',
            userName: 'Sarah Johnson',
            lastSeen: '2024-01-14T16:45:00Z',
            groupId: '2'
          }
        ],
        createdAt: '2024-01-12T14:30:00Z'
      }
    ];

    const mockUngrouped: Device[] = [
      {
        id: 'cam4',
        name: 'Parking Lot Camera',
        type: 'IP Camera',
        status: 'online',
        location: 'Parking Lot',
        userId: 'user3',
        userEmail: 'mike@company.com',
        userName: 'Mike Wilson',
        lastSeen: '2024-01-15T09:15:00Z'
      }
    ];

    setGroups(mockGroups);
    setUngroupedDevices(mockUngrouped);
  }, []);

  const filteredGroups = groups.filter(group => {
    const matchesSearch = group.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
                         group.userName.toLowerCase().includes(searchTerm.toLowerCase()) ||
                         group.userEmail.toLowerCase().includes(searchTerm.toLowerCase());
    const matchesUser = selectedUser === 'all' || group.userId === selectedUser;
    return matchesSearch && matchesUser;
  });

  const filteredUngrouped = ungroupedDevices.filter(device => {
    const matchesSearch = device.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
                         device.userName.toLowerCase().includes(searchTerm.toLowerCase());
    const matchesUser = selectedUser === 'all' || device.userId === selectedUser;
    return matchesSearch && matchesUser;
  });

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'online': return 'bg-green-100 text-green-800';
      case 'offline': return 'bg-red-100 text-red-800';
      case 'maintenance': return 'bg-yellow-100 text-yellow-800';
      default: return 'bg-gray-100 text-gray-800';
    }
  };

  const handleAddGroup = (groupData: any) => {
    const newGroup: Omit<DeviceGroup, 'id' | 'createdAt'> = {
      ...groupData,
      deviceCount: 0,
      devices: []
    };
    onAddGroup(newGroup);
    setShowAddGroup(false);
  };

  const AddGroupForm = ({ onSubmit, onCancel, initialData }: any) => {
    const [formData, setFormData] = useState({
      name: initialData?.name || '',
      description: initialData?.description || '',
      userId: initialData?.userId || '',
      userEmail: initialData?.userEmail || '',
      userName: initialData?.userName || ''
    });

    return (
      <Card className="mb-6">
        <CardHeader>
          <CardTitle>{initialData ? 'Edit Group' : 'Add New Device Group'}</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium mb-1">Group Name</label>
              <Input
                value={formData.name}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) => setFormData({...formData, name: e.target.value})}
                placeholder="Enter group name"
              />
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">User Email</label>
              <Input
                value={formData.userEmail}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) => setFormData({...formData, userEmail: e.target.value})}
                placeholder="user@company.com"
              />
            </div>
          </div>
          
          <div>
            <label className="block text-sm font-medium mb-1">Description</label>
            <Input
              value={formData.description}
              onChange={(e: React.ChangeEvent<HTMLInputElement>) => setFormData({...formData, description: e.target.value})}
              placeholder="Group description"
            />
          </div>
          
          <div>
            <label className="block text-sm font-medium mb-1">User Name</label>
            <Input
              value={formData.userName}
              onChange={(e: React.ChangeEvent<HTMLInputElement>) => setFormData({...formData, userName: e.target.value})}
              placeholder="User full name"
            />
          </div>

          <div className="flex gap-2">
            <Button onClick={() => onSubmit(formData)} className="bg-blue-600 hover:bg-blue-700">
              {initialData ? 'Update Group' : 'Create Group'}
            </Button>
            <Button variant="outline" onClick={onCancel}>
              Cancel
            </Button>
          </div>
        </CardContent>
      </Card>
    );
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex justify-between items-center">
        <div>
          <h2 className="text-2xl font-bold text-gray-900">Device Groups</h2>
          <p className="text-gray-600">Organize devices by users and locations</p>
        </div>
        <Button 
          onClick={() => setShowAddGroup(true)}
          className="bg-blue-600 hover:bg-blue-700"
        >
          <Plus className="w-4 h-4 mr-2" />
          Add Group
        </Button>
      </div>

      {/* Filters */}
      <Card>
        <CardContent className="pt-6">
          <div className="flex gap-4">
            <div className="flex-1">
              <div className="relative">
                <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400 w-4 h-4" />
                <Input
                  placeholder="Search groups, users, or devices..."
                  value={searchTerm}
                  onChange={(e: React.ChangeEvent<HTMLInputElement>) => setSearchTerm(e.target.value)}
                  className="pl-10"
                />
              </div>
            </div>
            <select
              value={selectedUser}
              onChange={(e) => setSelectedUser(e.target.value)}
              className="px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              <option value="all">All Users</option>
              <option value="user1">John Smith</option>
              <option value="user2">Sarah Johnson</option>
              <option value="user3">Mike Wilson</option>
            </select>
          </div>
        </CardContent>
      </Card>

      {/* Add/Edit Group Form */}
      {showAddGroup && (
        <AddGroupForm
          onSubmit={handleAddGroup}
          onCancel={() => setShowAddGroup(false)}
        />
      )}

      {editingGroup && (
        <AddGroupForm
          initialData={editingGroup}
          onSubmit={(data: any) => {
            onUpdateGroup(editingGroup.id, data);
            setEditingGroup(null);
          }}
          onCancel={() => setEditingGroup(null)}
        />
      )}

      {/* Device Groups */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {filteredGroups.map((group) => (
          <Card key={group.id} className="hover:shadow-lg transition-shadow">
            <CardHeader>
              <div className="flex justify-between items-start">
                <div>
                  <CardTitle className="flex items-center gap-2">
                    <Users className="w-5 h-5 text-blue-600" />
                    {group.name}
                  </CardTitle>
                  <p className="text-sm text-gray-600 mt-1">{group.description}</p>
                </div>
                <div className="flex gap-2">
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => setEditingGroup(group)}
                  >
                    <Edit className="w-4 h-4" />
                  </Button>
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => onDeleteGroup(group.id)}
                    className="text-red-600 hover:text-red-700"
                  >
                    <Trash2 className="w-4 h-4" />
                  </Button>
                </div>
              </div>
            </CardHeader>
            <CardContent>
              {/* User Info */}
              <div className="mb-4 p-3 bg-gray-50 rounded-lg">
                <div className="flex items-center gap-2 mb-1">
                  <Users className="w-4 h-4 text-gray-500" />
                  <span className="font-medium">{group.userName}</span>
                </div>
                <p className="text-sm text-gray-600">{group.userEmail}</p>
              </div>

              {/* Device Count */}
              <div className="flex items-center justify-between mb-4">
                <span className="text-sm font-medium">Devices</span>
                <Badge variant="secondary">{group.deviceCount} devices</Badge>
              </div>

              {/* Devices List */}
              <div className="space-y-2">
                {group.devices.slice(0, 3).map((device) => (
                  <div key={device.id} className="flex items-center justify-between p-2 bg-white border rounded">
                    <div className="flex items-center gap-2">
                      <Camera className="w-4 h-4 text-gray-500" />
                      <div>
                        <p className="text-sm font-medium">{device.name}</p>
                        <p className="text-xs text-gray-500 flex items-center gap-1">
                          <MapPin className="w-3 h-3" />
                          {device.location}
                        </p>
                      </div>
                    </div>
                    <Badge className={getStatusColor(device.status)}>
                      {device.status}
                    </Badge>
                  </div>
                ))}
                
                {group.devices.length > 3 && (
                  <p className="text-xs text-gray-500 text-center py-2">
                    +{group.devices.length - 3} more devices
                  </p>
                )}
                
                {group.devices.length === 0 && (
                  <p className="text-sm text-gray-500 text-center py-4">
                    No devices in this group
                  </p>
                )}
              </div>
            </CardContent>
          </Card>
        ))}
      </div>

      {/* Ungrouped Devices */}
      {filteredUngrouped.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Settings className="w-5 h-5 text-orange-600" />
              Ungrouped Devices
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {filteredUngrouped.map((device) => (
                <div key={device.id} className="p-4 border rounded-lg hover:shadow-md transition-shadow">
                  <div className="flex items-center justify-between mb-2">
                    <div className="flex items-center gap-2">
                      <Camera className="w-4 h-4 text-gray-500" />
                      <span className="font-medium">{device.name}</span>
                    </div>
                    <Badge className={getStatusColor(device.status)}>
                      {device.status}
                    </Badge>
                  </div>
                  
                  <p className="text-sm text-gray-600 mb-1">{device.userName}</p>
                  <p className="text-xs text-gray-500 flex items-center gap-1">
                    <MapPin className="w-3 h-3" />
                    {device.location}
                  </p>
                  
                  <Button 
                    variant="outline" 
                    size="sm" 
                    className="w-full mt-3"
                    onClick={() => {/* Handle assign to group */}}
                  >
                    Assign to Group
                  </Button>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      {/* Empty State */}
      {filteredGroups.length === 0 && filteredUngrouped.length === 0 && (
        <Card>
          <CardContent className="text-center py-12">
            <Users className="w-12 h-12 text-gray-400 mx-auto mb-4" />
            <h3 className="text-lg font-medium text-gray-900 mb-2">No device groups found</h3>
            <p className="text-gray-600 mb-4">
              {searchTerm || selectedUser !== 'all' 
                ? 'Try adjusting your filters' 
                : 'Create your first device group to organize devices by users'}
            </p>
            {!searchTerm && selectedUser === 'all' && (
              <Button onClick={() => setShowAddGroup(true)} className="bg-blue-600 hover:bg-blue-700">
                <Plus className="w-4 h-4 mr-2" />
                Create First Group
              </Button>
            )}
          </CardContent>
        </Card>
      )}
    </div>
  );
}

export default DeviceGrouping;