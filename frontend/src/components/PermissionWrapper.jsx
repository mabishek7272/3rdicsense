import React from 'react';
import { useAuth } from '../contexts/AuthContext';

// Role-based permission wrapper
export const PermissionWrapper = ({ 
  children, 
  requiredRole, 
  requiredPermission,
  fallback = null,
  showFallback = false 
}) => {
  const { user, hasRole, hasPermission } = useAuth();

  if (!user) {
    return showFallback ? fallback : null;
  }

  // Check role-based permission
  if (requiredRole && !hasRole(requiredRole)) {
    return showFallback ? fallback : null;
  }

  // Check specific permission
  if (requiredPermission && !hasPermission(requiredPermission)) {
    return showFallback ? fallback : null;
  }

  return children;
};

// Role badge component
export const RoleBadge = ({ role, className = '' }) => {
  const getRoleColor = (role) => {
    switch (role) {
      case 'owner':
        return 'bg-purple-100 text-purple-800 border-purple-200';
      case 'admin':
        return 'bg-blue-100 text-blue-800 border-blue-200';
      case 'subuser':
        return 'bg-green-100 text-green-800 border-green-200';
      default:
        return 'bg-gray-100 text-gray-800 border-gray-200';
    }
  };

  const getRoleLabel = (role) => {
    switch (role) {
      case 'owner':
        return 'Owner';
      case 'admin':
        return 'Admin';
      case 'subuser':
        return 'User';
      default:
        return 'Unknown';
    }
  };

  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border ${getRoleColor(role)} ${className}`}>
      {getRoleLabel(role)}
    </span>
  );
};

// Access denied component
export const AccessDenied = ({ 
  message = "You don't have permission to access this feature.",
  contactAdmin = true 
}) => {
  return (
    <div className="flex flex-col items-center justify-center p-8 text-center">
      <div className="w-16 h-16 mx-auto mb-4 text-gray-400">
        <svg fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 15v2m0 0v2m0-2h2m-2 0H10m9-7a9 9 0 11-18 0 9 9 0 0118 0z" />
        </svg>
      </div>
      <h3 className="text-lg font-medium text-gray-900 mb-2">Access Denied</h3>
      <p className="text-gray-600 mb-4">{message}</p>
      {contactAdmin && (
        <p className="text-sm text-gray-500">
          Contact your administrator if you believe this is an error.
        </p>
      )}
    </div>
  );
};

// No cameras assigned component
export const NoCamerasAssigned = () => {
  const { user } = useAuth();
  
  return (
    <div className="flex flex-col items-center justify-center p-8 text-center">
      <div className="w-16 h-16 mx-auto mb-4 text-gray-400">
        <svg fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 10l4.553-2.276A1 1 0 0121 8.618v6.764a1 1 0 01-1.447.894L15 14M5 18h8a2 2 0 002-2V8a2 2 0 00-2-2H5a2 2 0 00-2 2v8a2 2 0 002 2z" />
        </svg>
      </div>
      <h3 className="text-lg font-medium text-gray-900 mb-2">No Cameras Assigned</h3>
      <p className="text-gray-600 mb-4">
        You don't have access to any cameras yet.
      </p>
      {user?.role === 'subuser' && (
        <p className="text-sm text-gray-500">
          Contact your administrator to request camera access.
        </p>
      )}
    </div>
  );
};