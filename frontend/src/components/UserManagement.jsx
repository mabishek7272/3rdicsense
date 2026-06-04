import React, { useState, useEffect } from 'react';
import { useAuth } from '../contexts/AuthContext';
import { PermissionWrapper, RoleBadge } from './PermissionWrapper';
import SubuserModal from './SubuserModal';
import apiService from '../services/api';

const UserManagement = () => {
  const { user } = useAuth();
  const [subusers, setSubusers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [showCreateModal, setShowCreateModal] = useState(false);

  useEffect(() => {
    loadSubusers();
  }, []);

  const loadSubusers = async () => {
    try {
      setLoading(true);
      const data = await apiService.getSubusers();
      setSubusers(data || []);
      setError('');
    } catch (error) {
      console.error('Failed to load subusers:', error);
      setError(error.message);
    } finally {
      setLoading(false);
    }
  };

  const handleCreateSuccess = () => {
    loadSubusers();
  };

  const handleDeleteSubuser = async (subuserId) => {
    if (!confirm('Are you sure you want to delete this subuser?')) {
      return;
    }

    try {
      await apiService.deleteSubuser(subuserId);
      await loadSubusers();
    } catch (error) {
      console.error('Failed to delete subuser:', error);
      alert(error.message);
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center p-8">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
        <span className="ml-2">Loading users...</span>
      </div>
    );
  }

  return (
    <PermissionWrapper 
      requiredRole="admin"
      fallback={
        <div className="p-8 text-center">
          <h3 className="text-lg font-medium text-gray-900 mb-2">Access Denied</h3>
          <p className="text-gray-600">You need admin privileges to manage users.</p>
        </div>
      }
      showFallback
    >
      <div className="space-y-6">
        {/* Header */}
        <div className="flex justify-between items-center">
          <div>
            <h2 className="text-2xl font-bold text-gray-900">User Management</h2>
            <p className="text-gray-600">Manage subusers and their permissions</p>
          </div>
          <button
            onClick={() => setShowCreateModal(true)}
            className="px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 flex items-center"
          >
            <svg className="w-4 h-4 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
            </svg>
            Add Subuser
          </button>
        </div>

        {error && (
          <div className="p-4 bg-red-100 border border-red-400 text-red-700 rounded">
            Error: {error}
          </div>
        )}

        {/* Current User Info */}
        <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="font-medium text-blue-900">Your Account</h3>
              <p className="text-blue-700">{user?.email}</p>
            </div>
            <RoleBadge role={user?.role} />
          </div>
        </div>

        {/* Subusers List */}
        <div className="bg-white shadow rounded-lg">
          <div className="px-6 py-4 border-b border-gray-200">
            <h3 className="text-lg font-medium text-gray-900">
              Subusers ({subusers.length})
            </h3>
          </div>

          {subusers.length === 0 ? (
            <div className="p-8 text-center">
              <svg className="w-12 h-12 mx-auto text-gray-400 mb-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4.354a4 4 0 110 5.292M15 21H3v-1a6 6 0 0112 0v1zm0 0h6v-1a6 6 0 00-9-5.197m13.5-9a2.5 2.5 0 11-5 0 2.5 2.5 0 015 0z" />
              </svg>
              <h3 className="text-lg font-medium text-gray-900 mb-2">No Subusers</h3>
              <p className="text-gray-600 mb-4">Create subusers to delegate access to specific cameras and features.</p>
              <button
                onClick={() => setShowCreateModal(true)}
                className="px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700"
              >
                Create First Subuser
              </button>
            </div>
          ) : (
            <div className="divide-y divide-gray-200">
              {subusers.map(subuser => (
                <SubuserRow
                  key={subuser.id}
                  subuser={subuser}
                  onDelete={handleDeleteSubuser}
                  currentUserRole={user?.role}
                />
              ))}
            </div>
          )}
        </div>

        {/* Create Subuser Modal */}
        <SubuserModal
          isOpen={showCreateModal}
          onClose={() => setShowCreateModal(false)}
          onSuccess={handleCreateSuccess}
        />
      </div>
    </PermissionWrapper>
  );
};

const SubuserRow = ({ subuser, onDelete, currentUserRole }) => {
  const [expanded, setExpanded] = useState(false);

  const formatDate = (dateString) => {
    if (!dateString) return 'Never';
    return new Date(dateString).toLocaleDateString();
  };

  const getPermissionCount = (permissions) => {
    if (!permissions) return 0;
    return Object.values(permissions).filter(Boolean).length;
  };

  return (
    <div className="p-6">
      <div className="flex items-center justify-between">
        <div className="flex items-center space-x-4">
          <div className="w-10 h-10 bg-gray-200 rounded-full flex items-center justify-center">
            <span className="text-sm font-medium text-gray-600">
              {subuser.profile?.name?.charAt(0)?.toUpperCase() || 'U'}
            </span>
          </div>
          <div>
            <h4 className="text-sm font-medium text-gray-900">
              {subuser.profile?.name || 'Unnamed User'}
            </h4>
            <p className="text-sm text-gray-600">{subuser.username}</p>
          </div>
        </div>

        <div className="flex items-center space-x-4">
          <RoleBadge role={subuser.role || 'subuser'} />
          
          <div className="text-sm text-gray-500">
            <div>Access: {subuser.accessLevel || 'location'}</div>
            <div>Permissions: {getPermissionCount(subuser.permissions)}</div>
          </div>

          <div className="flex items-center space-x-2">
            <button
              onClick={() => setExpanded(!expanded)}
              className="text-gray-400 hover:text-gray-600"
            >
              <svg 
                className={`w-5 h-5 transform transition-transform ${expanded ? 'rotate-180' : ''}`}
                fill="none" 
                stroke="currentColor" 
                viewBox="0 0 24 24"
              >
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
              </svg>
            </button>

            {currentUserRole === 'owner' && (
              <button
                onClick={() => onDelete(subuser.id)}
                className="text-red-400 hover:text-red-600"
              >
                <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                </svg>
              </button>
            )}
          </div>
        </div>
      </div>

      {expanded && (
        <div className="mt-4 pl-14 space-y-3">
          {/* Contact Info */}
          <div>
            <h5 className="text-sm font-medium text-gray-700 mb-1">Contact</h5>
            <p className="text-sm text-gray-600">
              Phone: {subuser.profile?.phone || 'Not provided'}
            </p>
          </div>

          {/* Access Details */}
          <div>
            <h5 className="text-sm font-medium text-gray-700 mb-1">Access</h5>
            <div className="text-sm text-gray-600">
              <p>Level: {subuser.accessLevel || 'location'}</p>
              <p>Locations: {subuser.allowedLocationIds?.length || 0}</p>
              <p>Cameras: {subuser.allowedCameraIds?.length || 0}</p>
            </div>
          </div>

          {/* Permissions */}
          <div>
            <h5 className="text-sm font-medium text-gray-700 mb-1">Permissions</h5>
            <div className="flex flex-wrap gap-2">
              {subuser.permissions && Object.entries(subuser.permissions).map(([key, value]) => (
                <span
                  key={key}
                  className={`px-2 py-1 rounded-full text-xs ${
                    value 
                      ? 'bg-green-100 text-green-800' 
                      : 'bg-gray-100 text-gray-600'
                  }`}
                >
                  {key.replace('can_', '').replace('_', ' ')}
                </span>
              ))}
            </div>
          </div>

          {/* Activity */}
          <div>
            <h5 className="text-sm font-medium text-gray-700 mb-1">Activity</h5>
            <div className="text-sm text-gray-600">
              <p>Created: {formatDate(subuser.createdAt)}</p>
              <p>Last Login: {formatDate(subuser.lastLogin)}</p>
              <p>Status: {subuser.isActive ? 'Active' : 'Inactive'}</p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default UserManagement;