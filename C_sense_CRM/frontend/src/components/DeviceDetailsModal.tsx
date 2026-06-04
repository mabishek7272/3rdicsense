import React from 'react';
import { Device, DeviceStatus, AlertType } from '@/types';

interface DeviceDetailsModalProps {
  isOpen: boolean;
  onClose: () => void;
  device: Device;
}

const DeviceDetailsModal: React.FC<DeviceDetailsModalProps> = ({
  isOpen,
  onClose,
  device,
}) => {
  const getStatusBadge = (status: DeviceStatus) => {
    const statusConfig = {
      [DeviceStatus.ACTIVE]: 'bg-green-100 text-green-800',
      [DeviceStatus.OFFLINE]: 'bg-gray-100 text-gray-800',
      [DeviceStatus.ERROR]: 'bg-red-100 text-red-800',
      [DeviceStatus.MAINTENANCE]: 'bg-yellow-100 text-yellow-800',
    };

    return (
      <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${statusConfig[status]}`}>
        {status.charAt(0).toUpperCase() + status.slice(1)}
      </span>
    );
  };

  const formatDate = (dateString?: string) => {
    if (!dateString) return 'N/A';
    return new Date(dateString).toLocaleString();
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 bg-gray-600 bg-opacity-50 overflow-y-auto h-full w-full z-50">
      <div className="relative top-20 mx-auto p-5 border w-11/12 md:w-3/4 lg:w-2/3 shadow-lg rounded-md bg-white">
        <div className="flex items-center justify-between border-b pb-3">
          <h3 className="text-lg font-semibold text-gray-900">Device Details</h3>
          <button
            onClick={onClose}
            className="text-gray-400 hover:text-gray-600"
          >
            <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        <div className="mt-4">
          {/* Device Header */}
          <div className="flex items-start justify-between mb-6">
            <div>
              <h2 className="text-2xl font-bold text-gray-900">{device.name}</h2>
              <p className="text-sm text-gray-500 mt-1">Device ID: {device.device_id}</p>
            </div>
            <div className="flex flex-col items-end space-y-2">
              {getStatusBadge(device.status)}
              <div className="text-sm text-gray-500">
                Last seen: {formatDate(device.last_heartbeat)}
              </div>
            </div>
          </div>

          {/* Statistics Cards */}
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-6">
            <div className="bg-blue-50 p-4 rounded-lg">
              <div className="text-2xl font-bold text-blue-600">{device.alert_count || 0}</div>
              <div className="text-sm text-blue-800">Total Alerts</div>
            </div>
            <div className="bg-green-50 p-4 rounded-lg">
              <div className="text-2xl font-bold text-green-600">
                {device.use_cases?.filter(uc => uc.enabled).length || 0}
              </div>
              <div className="text-sm text-green-800">Active Use Cases</div>
            </div>
            <div className="bg-indigo-50 p-4 rounded-lg">
              <div className="text-2xl font-bold text-indigo-600">
                {device.last_heartbeat 
                  ? Math.floor((Date.now() - new Date(device.last_heartbeat).getTime()) / (1000 * 60 * 60 * 24))
                  : 'N/A'
                }
              </div>
              <div className="text-sm text-indigo-800">Days Online</div>
            </div>
            <div className="bg-purple-50 p-4 rounded-lg">
              <div className="text-2xl font-bold text-purple-600">
                {device.created_at 
                  ? Math.floor((Date.now() - new Date(device.created_at).getTime()) / (1000 * 60 * 60 * 24))
                  : 'N/A'
                }
              </div>
              <div className="text-sm text-purple-800">Days Active</div>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Basic Information */}
            <div className="card">
              <h3 className="text-lg font-medium text-gray-900 mb-4">Basic Information</h3>
              <dl className="space-y-3">
                <div>
                  <dt className="text-sm font-medium text-gray-500">Device Name</dt>
                  <dd className="text-sm text-gray-900">{device.name}</dd>
                </div>
                <div>
                  <dt className="text-sm font-medium text-gray-500">Device ID</dt>
                  <dd className="text-sm text-gray-900 font-mono">{device.device_id}</dd>
                </div>
                <div>
                  <dt className="text-sm font-medium text-gray-500">Customer ID</dt>
                  <dd className="text-sm text-gray-900">{device.customer_id || 'Unknown'}</dd>
                </div>
                <div>
                  <dt className="text-sm font-medium text-gray-500">IP Address</dt>
                  <dd className="text-sm text-gray-900 font-mono">{device.ip_address}</dd>
                </div>
                <div>
                  <dt className="text-sm font-medium text-gray-500">Status</dt>
                  <dd className="text-sm text-gray-900">{getStatusBadge(device.status)}</dd>
                </div>
              </dl>
            </div>

            {/* Location Information */}
            <div className="card">
              <h3 className="text-lg font-medium text-gray-900 mb-4">Location Information</h3>
              <dl className="space-y-3">
                <div>
                  <dt className="text-sm font-medium text-gray-500">Address</dt>
                  <dd className="text-sm text-gray-900">
                    {device.location?.address || 'Not specified'}
                  </dd>
                </div>
                <div>
                  <dt className="text-sm font-medium text-gray-500">Coordinates</dt>
                  <dd className="text-sm text-gray-900 font-mono">
                    {device.location?.latitude && device.location?.longitude
                      ? `${device.location.latitude}, ${device.location.longitude}`
                      : 'Not specified'
                    }
                  </dd>
                </div>
                {device.location?.latitude && device.location?.longitude && (
                  <div>
                    <dt className="text-sm font-medium text-gray-500">Map</dt>
                    <dd className="text-sm">
                      <a
                        href={`https://maps.google.com/?q=${device.location.latitude},${device.location.longitude}`}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="text-blue-600 hover:text-blue-800"
                      >
                        View on Google Maps
                      </a>
                    </dd>
                  </div>
                )}
              </dl>
            </div>

            {/* Use Cases */}
            <div className="card">
              <h3 className="text-lg font-medium text-gray-900 mb-4">Surveillance Use Cases</h3>
              {device.use_cases && device.use_cases.length > 0 ? (
                <div className="space-y-2">
                  {device.use_cases.map((useCase, index) => (
                    <div key={index} className="flex items-center justify-between">
                      <span className="text-sm text-gray-900">
                        {useCase.type.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase())}
                      </span>
                      <span className={`inline-flex items-center px-2 py-1 rounded-full text-xs font-medium ${
                        useCase.enabled 
                          ? 'bg-green-100 text-green-800' 
                          : 'bg-gray-100 text-gray-800'
                      }`}>
                        {useCase.enabled ? 'Enabled' : 'Disabled'}
                      </span>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="text-sm text-gray-500">No use cases configured</div>
              )}
            </div>

            {/* System Information */}
            <div className="card">
              <h3 className="text-lg font-medium text-gray-900 mb-4">System Information</h3>
              <dl className="space-y-3">
                <div>
                  <dt className="text-sm font-medium text-gray-500">Created</dt>
                  <dd className="text-sm text-gray-900">{formatDate(device.created_at)}</dd>
                </div>
                <div>
                  <dt className="text-sm font-medium text-gray-500">Last Updated</dt>
                  <dd className="text-sm text-gray-900">{formatDate(device.updated_at)}</dd>
                </div>
                <div>
                  <dt className="text-sm font-medium text-gray-500">Last Heartbeat</dt>
                  <dd className="text-sm text-gray-900">{formatDate(device.last_heartbeat)}</dd>
                </div>
                <div>
                  <dt className="text-sm font-medium text-gray-500">Connection Status</dt>
                  <dd className="text-sm">
                    <span className={`inline-flex items-center px-2 py-1 rounded-full text-xs font-medium ${
                      device.last_heartbeat && 
                      (Date.now() - new Date(device.last_heartbeat).getTime()) < 5 * 60 * 1000
                        ? 'bg-green-100 text-green-800'
                        : 'bg-red-100 text-red-800'
                    }`}>
                      {device.last_heartbeat && 
                       (Date.now() - new Date(device.last_heartbeat).getTime()) < 5 * 60 * 1000
                        ? 'Online'
                        : 'Offline'
                      }
                    </span>
                  </dd>
                </div>
              </dl>
            </div>
          </div>

          {/* Quick Actions */}
          <div className="mt-6 border-t pt-6">
            <h3 className="text-lg font-medium text-gray-900 mb-4">Quick Actions</h3>
            <div className="flex flex-wrap gap-3">
              <button className="btn-primary">
                <svg className="mr-2 h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
                </svg>
                Restart Device
              </button>
              <button className="btn-secondary">
                <svg className="mr-2 h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
                </svg>
                View Alerts
              </button>
              <button className="btn-secondary">
                <svg className="mr-2 h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z" />
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                </svg>
                Configuration
              </button>
              <button className="btn-secondary">
                <svg className="mr-2 h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                </svg>
                Download Logs
              </button>
            </div>
          </div>

          {/* Close Button */}
          <div className="flex justify-end mt-6 pt-6 border-t">
            <button
              onClick={onClose}
              className="btn-primary"
            >
              Close
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

export default DeviceDetailsModal;
