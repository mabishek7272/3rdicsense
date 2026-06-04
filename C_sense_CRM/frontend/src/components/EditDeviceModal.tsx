import React, { useState, useEffect } from 'react';
import { useMutation } from 'react-query';
import { toast } from 'react-hot-toast';
import { deviceAPI } from '@/services/api';
import { Device, DeviceCreate, DeviceStatus, AlertType, Customer } from '@/types';

interface EditDeviceModalProps {
  isOpen: boolean;
  onClose: () => void;
  device: Device;
  onDeviceUpdated: () => void;
  customers: Customer[];
}

const EditDeviceModal: React.FC<EditDeviceModalProps> = ({
  isOpen,
  onClose,
  device,
  onDeviceUpdated,
  customers,
}) => {
  const [formData, setFormData] = useState<Partial<DeviceCreate>>({
    name: '',
    device_id: '',
    customer_id: '',
    ip_address: '',
    status: DeviceStatus.OFFLINE,
    location: {
      address: '',
      latitude: 0,
      longitude: 0,
    },
    use_cases: [],
  });

  const updateMutation = useMutation(
    (deviceData: Partial<DeviceCreate>) => deviceAPI.updateDevice(device.id, deviceData),
    {
      onSuccess: () => {
        toast.success('Device updated successfully');
        onDeviceUpdated();
      },
      onError: (error: any) => {
        toast.error(error.response?.data?.detail || 'Failed to update device');
      },
    }
  );

  useEffect(() => {
    if (device && isOpen) {
      setFormData({
        name: device.name,
        device_id: device.device_id,
        customer_id: device.customer_id,
        ip_address: device.ip_address,
        status: device.status,
        location: device.location || {
          address: '',
          latitude: 0,
          longitude: 0,
        },
        use_cases: device.use_cases || [],
      });
    }
  }, [device, isOpen]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    updateMutation.mutate(formData);
  };

  const handleUseCaseChange = (type: AlertType, enabled: boolean) => {
    setFormData(prev => ({
      ...prev,
      use_cases: enabled
        ? [...(prev.use_cases || []), { type, enabled: true }]
        : (prev.use_cases || []).filter(uc => uc.type !== type),
    }));
  };

  const isUseCaseEnabled = (type: AlertType) => {
    return (formData.use_cases || []).some(uc => uc.type === type && uc.enabled);
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 bg-gray-600 bg-opacity-50 overflow-y-auto h-full w-full z-50">
      <div className="relative top-20 mx-auto p-5 border w-11/12 md:w-3/4 lg:w-1/2 shadow-lg rounded-md bg-white">
        <div className="flex items-center justify-between border-b pb-3">
          <h3 className="text-lg font-semibold text-gray-900">Edit Device</h3>
          <button
            onClick={onClose}
            className="text-gray-400 hover:text-gray-600"
          >
            <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        {/* Device Statistics */}
        <div className="mt-4 grid grid-cols-1 md:grid-cols-3 gap-4 p-4 bg-gray-50 rounded-lg">
          <div className="text-center">
            <div className="text-2xl font-bold text-blue-600">{device.alert_count || 0}</div>
            <div className="text-sm text-gray-500">Total Alerts</div>
          </div>
          <div className="text-center">
            <div className="text-2xl font-bold text-green-600">
              {device.last_heartbeat ? 'Online' : 'Offline'}
            </div>
            <div className="text-sm text-gray-500">Connection Status</div>
          </div>
          <div className="text-center">
            <div className="text-2xl font-bold text-indigo-600">
              {device.created_at ? new Date(device.created_at).toLocaleDateString() : 'N/A'}
            </div>
            <div className="text-sm text-gray-500">Created</div>
          </div>
        </div>

        <form onSubmit={handleSubmit} className="mt-4 space-y-4">
          {/* Basic Information */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label htmlFor="name" className="block text-sm font-medium text-gray-700">
                Device Name *
              </label>
              <input
                type="text"
                id="name"
                required
                value={formData.name || ''}
                onChange={(e) => setFormData(prev => ({ ...prev, name: e.target.value }))}
                className="mt-1 block w-full border-gray-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500 sm:text-sm"
                placeholder="Enter device name"
              />
            </div>

            <div>
              <label htmlFor="device_id" className="block text-sm font-medium text-gray-700">
                Device ID *
              </label>
              <input
                type="text"
                id="device_id"
                required
                value={formData.device_id || ''}
                onChange={(e) => setFormData(prev => ({ ...prev, device_id: e.target.value }))}
                className="mt-1 block w-full border-gray-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500 sm:text-sm"
                placeholder="Enter unique device ID"
              />
            </div>

            <div>
              <label htmlFor="customer_id" className="block text-sm font-medium text-gray-700">
                Customer *
              </label>
              <select
                id="customer_id"
                required
                value={formData.customer_id || ''}
                onChange={(e) => setFormData(prev => ({ ...prev, customer_id: e.target.value }))}
                className="mt-1 block w-full border-gray-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500 sm:text-sm"
              >
                <option value="">Select a customer</option>
                {customers.map((customer) => (
                  <option key={customer.id} value={customer.id}>
                    {customer.name}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label htmlFor="ip_address" className="block text-sm font-medium text-gray-700">
                IP Address *
              </label>
              <input
                type="text"
                id="ip_address"
                required
                value={formData.ip_address || ''}
                onChange={(e) => setFormData(prev => ({ ...prev, ip_address: e.target.value }))}
                className="mt-1 block w-full border-gray-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500 sm:text-sm"
                placeholder="192.168.1.100"
                pattern="^(?:(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.){3}(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)$"
              />
            </div>

            <div>
              <label htmlFor="status" className="block text-sm font-medium text-gray-700">
                Status
              </label>
              <select
                id="status"
                value={formData.status || DeviceStatus.OFFLINE}
                onChange={(e) => setFormData(prev => ({ ...prev, status: e.target.value as DeviceStatus }))}
                className="mt-1 block w-full border-gray-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500 sm:text-sm"
              >
                <option value={DeviceStatus.OFFLINE}>Offline</option>
                <option value={DeviceStatus.ACTIVE}>Active</option>
                <option value={DeviceStatus.MAINTENANCE}>Maintenance</option>
                <option value={DeviceStatus.ERROR}>Error</option>
              </select>
            </div>
          </div>

          {/* Location Information */}
          <div className="border-t pt-4">
            <h4 className="text-lg font-medium text-gray-900 mb-3">Location Information</h4>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div className="md:col-span-2">
                <label htmlFor="address" className="block text-sm font-medium text-gray-700">
                  Address
                </label>
                <input
                  type="text"
                  id="address"
                  value={formData.location?.address || ''}
                  onChange={(e) => setFormData(prev => ({
                    ...prev,
                    location: {
                      ...prev.location!,
                      address: e.target.value,
                    },
                  }))}
                  className="mt-1 block w-full border-gray-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500 sm:text-sm"
                  placeholder="Enter device location"
                />
              </div>

              <div className="grid grid-cols-2 gap-2">
                <div>
                  <label htmlFor="latitude" className="block text-sm font-medium text-gray-700">
                    Latitude
                  </label>
                  <input
                    type="number"
                    id="latitude"
                    step="any"
                    value={formData.location?.latitude || ''}
                    onChange={(e) => setFormData(prev => ({
                      ...prev,
                      location: {
                        ...prev.location!,
                        latitude: parseFloat(e.target.value) || 0,
                      },
                    }))}
                    className="mt-1 block w-full border-gray-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500 sm:text-sm"
                    placeholder="0.0"
                  />
                </div>

                <div>
                  <label htmlFor="longitude" className="block text-sm font-medium text-gray-700">
                    Longitude
                  </label>
                  <input
                    type="number"
                    id="longitude"
                    step="any"
                    value={formData.location?.longitude || ''}
                    onChange={(e) => setFormData(prev => ({
                      ...prev,
                      location: {
                        ...prev.location!,
                        longitude: parseFloat(e.target.value) || 0,
                      },
                    }))}
                    className="mt-1 block w-full border-gray-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500 sm:text-sm"
                    placeholder="0.0"
                  />
                </div>
              </div>
            </div>
          </div>

          {/* Use Cases */}
          <div className="border-t pt-4">
            <h4 className="text-lg font-medium text-gray-900 mb-3">Surveillance Use Cases</h4>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
              {Object.values(AlertType).map((type) => (
                <label key={type} className="flex items-center">
                  <input
                    type="checkbox"
                    checked={isUseCaseEnabled(type)}
                    onChange={(e) => handleUseCaseChange(type, e.target.checked)}
                    className="h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300 rounded"
                  />
                  <span className="ml-2 text-sm text-gray-700">
                    {type.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase())}
                  </span>
                </label>
              ))}
            </div>
          </div>

          {/* Form Actions */}
          <div className="flex justify-end space-x-3 pt-4 border-t">
            <button
              type="button"
              onClick={onClose}
              className="btn-secondary"
              disabled={updateMutation.isLoading}
            >
              Cancel
            </button>
            <button
              type="submit"
              className="btn-primary"
              disabled={updateMutation.isLoading}
            >
              {updateMutation.isLoading ? (
                <div className="flex items-center">
                  <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white mr-2"></div>
                  Updating Device...
                </div>
              ) : (
                'Update Device'
              )}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};

export default EditDeviceModal;
