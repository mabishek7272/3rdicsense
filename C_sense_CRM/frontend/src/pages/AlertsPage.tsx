import React, { useState, useEffect } from 'react';
import { useQuery, useMutation, useQueryClient } from 'react-query';
import { toast } from 'react-hot-toast';
import { alertAPI, deviceAPI, customerAPI } from '@/services/api';
import { 
  Alert, 
  AlertFilters, 
  AlertSeverity, 
  AlertType, 
  Device, 
  Customer 
} from '@/types';
import AlertDetailsModal from '../components/AlertDetailsModal';

const AlertsPage: React.FC = () => {
  const [searchTerm, setSearchTerm] = useState('');
  const [filters, setFilters] = useState<AlertFilters>({});
  const [selectedAlert, setSelectedAlert] = useState<Alert | null>(null);
  const [isDetailsModalOpen, setIsDetailsModalOpen] = useState(false);
  const [currentPage, setCurrentPage] = useState(1);
  const [itemsPerPage] = useState(10);

  const queryClient = useQueryClient();

  // Fetch alerts with filters
  const { 
    data: alertsData, 
    isLoading, 
    error,
    refetch 
  } = useQuery(
    ['alerts', currentPage, itemsPerPage, searchTerm, filters],
    () => alertAPI.getAlerts(
      (currentPage - 1) * itemsPerPage, // API expects skip value
      itemsPerPage,
      {
        ...filters,
        search: searchTerm || undefined
      }
    ),
    {
      keepPreviousData: true,
      staleTime: 30000,
    }
  );

  // Fetch devices for dropdown
  const { data: devicesData } = useQuery(
    ['devices-dropdown'],
    () => deviceAPI.getDevices(0, 1000, {}),
    {
      staleTime: 300000, // 5 minutes
    }
  );

  // Fetch customers for dropdown
  const { data: customersData } = useQuery(
    ['customers-dropdown'],
    () => customerAPI.getCustomers(1, 1000, {}),
    {
      staleTime: 300000, // 5 minutes
    }
  );

  // Acknowledge alert mutation
  const acknowledgeMutation = useMutation(
    (alertId: string) => alertAPI.acknowledgeAlert(alertId),
    {
      onSuccess: () => {
        queryClient.invalidateQueries(['alerts']);
        toast.success('Alert acknowledged successfully');
      },
      onError: (error: any) => {
        toast.error(error.response?.data?.detail || 'Failed to acknowledge alert');
      },
    }
  );

  // Resolve alert mutation
  const resolveMutation = useMutation(
    (alertId: string) => alertAPI.resolveAlert(alertId),
    {
      onSuccess: () => {
        queryClient.invalidateQueries(['alerts']);
        toast.success('Alert resolved successfully');
      },
      onError: (error: any) => {
        toast.error(error.response?.data?.detail || 'Failed to resolve alert');
      },
    }
  );

  const handleAcknowledgeAlert = (alert: Alert) => {
    if (!alert.acknowledged) {
      acknowledgeMutation.mutate(alert.id);
    }
  };

  const handleResolveAlert = (alert: Alert) => {
    if (!alert.resolved) {
      resolveMutation.mutate(alert.id);
    }
  };

  const handleViewDetails = (alert: Alert) => {
    setSelectedAlert(alert);
    setIsDetailsModalOpen(true);
  };

  const getSeverityBadge = (severity: AlertSeverity) => {
    const severityConfig = {
      [AlertSeverity.LOW]: 'bg-green-100 text-green-800',
      [AlertSeverity.MEDIUM]: 'bg-yellow-100 text-yellow-800',
      [AlertSeverity.HIGH]: 'bg-orange-100 text-orange-800',
      [AlertSeverity.CRITICAL]: 'bg-red-100 text-red-800',
    };

    return (
      <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${severityConfig[severity]}`}>
        {severity.charAt(0).toUpperCase() + severity.slice(1)}
      </span>
    );
  };

  const getSeverityIcon = (severity: AlertSeverity) => {
    const iconConfig = {
      [AlertSeverity.LOW]: (
        <div className="flex-shrink-0 w-2.5 h-2.5 bg-green-400 rounded-full"></div>
      ),
      [AlertSeverity.MEDIUM]: (
        <div className="flex-shrink-0 w-2.5 h-2.5 bg-yellow-400 rounded-full"></div>
      ),
      [AlertSeverity.HIGH]: (
        <div className="flex-shrink-0 w-2.5 h-2.5 bg-orange-400 rounded-full"></div>
      ),
      [AlertSeverity.CRITICAL]: (
        <div className="flex-shrink-0 w-2.5 h-2.5 bg-red-400 rounded-full animate-pulse"></div>
      ),
    };

    return iconConfig[severity];
  };

  const getAlertTypeDisplay = (type: AlertType) => {
    return type.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
  };

  const getDeviceName = (deviceId: string) => {
    const device = devicesData?.items?.find(d => d.id === deviceId);
    return device?.name || 'Unknown Device';
  };

  const getCustomerName = (customerId: string) => {
    const customer = customersData?.items?.find(c => c.id === customerId);
    return customer?.name || 'Unknown Customer';
  };

  const formatTimestamp = (timestamp: string) => {
    return new Date(timestamp).toLocaleString();
  };

  const totalPages = Math.ceil((alertsData?.total || 0) / itemsPerPage);

  if (error) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="text-center">
          <div className="text-red-600 text-lg mb-4">Failed to load alerts</div>
          <button 
            onClick={() => refetch()}
            className="btn-primary"
          >
            Try Again
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div className="sm:flex sm:items-center sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Alerts</h1>
          <p className="mt-2 text-sm text-gray-700">
            Monitor and manage surveillance alerts from all devices
          </p>
        </div>
        <div className="mt-4 sm:mt-0">
          <button
            onClick={() => refetch()}
            className="btn-secondary mr-3"
          >
            <svg className="mr-2 h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
            </svg>
            Refresh
          </button>
        </div>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-4">
        <div className="card">
          <div className="flex items-center">
            <div className="flex-shrink-0">
              <div className="p-3 rounded-md bg-blue-500">
                <svg className="h-6 w-6 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-2.5L13.732 4c-.77-.833-1.964-.833-2.732 0L3.732 16.5c-.77.833.192 2.5 1.732 2.5z" />
                </svg>
              </div>
            </div>
            <div className="ml-5 w-0 flex-1">
              <dl>
                <dt className="text-sm font-medium text-gray-500 truncate">Total Alerts</dt>
                <dd className="text-2xl font-semibold text-gray-900">{alertsData?.total || 0}</dd>
              </dl>
            </div>
          </div>
        </div>

        <div className="card">
          <div className="flex items-center">
            <div className="flex-shrink-0">
              <div className="p-3 rounded-md bg-red-500">
                <svg className="h-6 w-6 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-2.5L13.732 4c-.77-.833-1.964-.833-2.732 0L3.732 16.5c-.77.833.192 2.5 1.732 2.5z" />
                </svg>
              </div>
            </div>
            <div className="ml-5 w-0 flex-1">
              <dl>
                <dt className="text-sm font-medium text-gray-500 truncate">Critical</dt>
                <dd className="text-2xl font-semibold text-gray-900">
                  {alertsData?.items?.filter(a => a.severity === AlertSeverity.CRITICAL).length || 0}
                </dd>
              </dl>
            </div>
          </div>
        </div>

        <div className="card">
          <div className="flex items-center">
            <div className="flex-shrink-0">
              <div className="p-3 rounded-md bg-yellow-500">
                <svg className="h-6 w-6 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 17h5l-5 5v-5zM9 17v5l-5-5h5zM21 3H3v12h18V3z" />
                </svg>
              </div>
            </div>
            <div className="ml-5 w-0 flex-1">
              <dl>
                <dt className="text-sm font-medium text-gray-500 truncate">Unacknowledged</dt>
                <dd className="text-2xl font-semibold text-gray-900">
                  {alertsData?.items?.filter(a => !a.acknowledged).length || 0}
                </dd>
              </dl>
            </div>
          </div>
        </div>

        <div className="card">
          <div className="flex items-center">
            <div className="flex-shrink-0">
              <div className="p-3 rounded-md bg-green-500">
                <svg className="h-6 w-6 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                </svg>
              </div>
            </div>
            <div className="ml-5 w-0 flex-1">
              <dl>
                <dt className="text-sm font-medium text-gray-500 truncate">Resolved</dt>
                <dd className="text-2xl font-semibold text-gray-900">
                  {alertsData?.items?.filter(a => a.resolved).length || 0}
                </dd>
              </dl>
            </div>
          </div>
        </div>
      </div>

      {/* Filters and Search */}
      <div className="card">
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-5">
          <div>
            <label htmlFor="search" className="block text-sm font-medium text-gray-700">
              Search
            </label>
            <input
              type="text"
              id="search"
              placeholder="Search alerts..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="mt-1 block w-full border-gray-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500 sm:text-sm"
            />
          </div>

          <div>
            <label htmlFor="severity" className="block text-sm font-medium text-gray-700">
              Severity
            </label>
            <select
              id="severity"
              value={filters.severity || ''}
              onChange={(e) => setFilters(prev => ({ 
                ...prev, 
                severity: e.target.value as AlertSeverity || undefined 
              }))}
              className="mt-1 block w-full border-gray-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500 sm:text-sm"
            >
              <option value="">All Severities</option>
              <option value={AlertSeverity.LOW}>Low</option>
              <option value={AlertSeverity.MEDIUM}>Medium</option>
              <option value={AlertSeverity.HIGH}>High</option>
              <option value={AlertSeverity.CRITICAL}>Critical</option>
            </select>
          </div>

          <div>
            <label htmlFor="type" className="block text-sm font-medium text-gray-700">
              Type
            </label>
            <select
              id="type"
              value={filters.alert_type || ''}
              onChange={(e) => setFilters(prev => ({ 
                ...prev, 
                alert_type: e.target.value as AlertType || undefined 
              }))}
              className="mt-1 block w-full border-gray-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500 sm:text-sm"
            >
              <option value="">All Types</option>
              {Object.values(AlertType).map((type) => (
                <option key={type} value={type}>
                  {getAlertTypeDisplay(type)}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label htmlFor="status" className="block text-sm font-medium text-gray-700">
              Status
            </label>
            <select
              id="status"
              value={
                filters.acknowledged === true && filters.resolved === true ? 'resolved' :
                filters.acknowledged === true ? 'acknowledged' :
                filters.acknowledged === false ? 'unacknowledged' : ''
              }
              onChange={(e) => {
                const value = e.target.value;
                setFilters(prev => ({
                  ...prev,
                  acknowledged: value === 'acknowledged' || value === 'resolved' ? true : 
                               value === 'unacknowledged' ? false : undefined,
                  resolved: value === 'resolved' ? true : undefined
                }));
              }}
              className="mt-1 block w-full border-gray-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500 sm:text-sm"
            >
              <option value="">All Statuses</option>
              <option value="unacknowledged">Unacknowledged</option>
              <option value="acknowledged">Acknowledged</option>
              <option value="resolved">Resolved</option>
            </select>
          </div>

          <div>
            <label htmlFor="device" className="block text-sm font-medium text-gray-700">
              Device
            </label>
            <select
              id="device"
              value={filters.device_id || ''}
              onChange={(e) => setFilters(prev => ({ 
                ...prev, 
                device_id: e.target.value || undefined 
              }))}
              className="mt-1 block w-full border-gray-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500 sm:text-sm"
            >
              <option value="">All Devices</option>
              {devicesData?.items?.map((device) => (
                <option key={device.id} value={device.id}>
                  {device.name}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="mt-4 flex justify-end">
          <button
            onClick={() => {
              setSearchTerm('');
              setFilters({});
              setCurrentPage(1);
            }}
            className="btn-secondary"
          >
            Clear Filters
          </button>
        </div>
      </div>

      {/* Alerts Table */}
      <div className="card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-gray-200">
            <thead className="bg-gray-50">
              <tr>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Alert
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Severity
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Device
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Customer
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Status
                </th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Timestamp
                </th>
                <th className="px-6 py-3 text-right text-xs font-medium text-gray-500 uppercase tracking-wider">
                  Actions
                </th>
              </tr>
            </thead>
            <tbody className="bg-white divide-y divide-gray-200">
              {isLoading ? (
                <tr>
                  <td colSpan={7} className="px-6 py-4 text-center">
                    <div className="flex justify-center items-center">
                      <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
                      <span className="ml-2 text-gray-500">Loading alerts...</span>
                    </div>
                  </td>
                </tr>
              ) : alertsData?.items?.length === 0 ? (
                <tr>
                  <td colSpan={7} className="px-6 py-4 text-center text-gray-500">
                    No alerts found
                  </td>
                </tr>
              ) : (
                alertsData?.items?.map((alert) => (
                  <tr key={alert.id} className="hover:bg-gray-50">
                    <td className="px-6 py-4 whitespace-nowrap">
                      <div className="flex items-center">
                        {getSeverityIcon(alert.severity)}
                        <div className="ml-3">
                          <div className="text-sm font-medium text-gray-900">
                            {getAlertTypeDisplay(alert.type)}
                          </div>
                          <div className="text-sm text-gray-500 max-w-xs truncate">
                            {alert.message}
                          </div>
                        </div>
                      </div>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      {getSeverityBadge(alert.severity)}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      <div className="text-sm text-gray-900">{getDeviceName(alert.device_id)}</div>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      <div className="text-sm text-gray-900">{getCustomerName(alert.customer_id)}</div>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      <div className="flex flex-col space-y-1">
                        {alert.resolved ? (
                          <span className="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium bg-green-100 text-green-800">
                            Resolved
                          </span>
                        ) : alert.acknowledged ? (
                          <span className="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium bg-yellow-100 text-yellow-800">
                            Acknowledged
                          </span>
                        ) : (
                          <span className="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium bg-red-100 text-red-800">
                            New
                          </span>
                        )}
                      </div>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                      {formatTimestamp(alert.timestamp)}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-right text-sm font-medium space-x-2">
                      <button
                        onClick={() => handleViewDetails(alert)}
                        className="text-blue-600 hover:text-blue-900"
                      >
                        View
                      </button>
                      {!alert.acknowledged && (
                        <button
                          onClick={() => handleAcknowledgeAlert(alert)}
                          className="text-yellow-600 hover:text-yellow-900"
                          disabled={acknowledgeMutation.isLoading}
                        >
                          Acknowledge
                        </button>
                      )}
                      {!alert.resolved && (
                        <button
                          onClick={() => handleResolveAlert(alert)}
                          className="text-green-600 hover:text-green-900"
                          disabled={resolveMutation.isLoading}
                        >
                          Resolve
                        </button>
                      )}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination */}
        {totalPages > 1 && (
          <div className="bg-white px-4 py-3 flex items-center justify-between border-t border-gray-200">
            <div className="flex-1 flex justify-between sm:hidden">
              <button
                onClick={() => setCurrentPage(Math.max(1, currentPage - 1))}
                disabled={currentPage === 1}
                className="relative inline-flex items-center px-4 py-2 border border-gray-300 text-sm font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                Previous
              </button>
              <button
                onClick={() => setCurrentPage(Math.min(totalPages, currentPage + 1))}
                disabled={currentPage === totalPages}
                className="ml-3 relative inline-flex items-center px-4 py-2 border border-gray-300 text-sm font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
              >
                Next
              </button>
            </div>
            <div className="hidden sm:flex-1 sm:flex sm:items-center sm:justify-between">
              <div>
                <p className="text-sm text-gray-700">
                  Showing <span className="font-medium">{(currentPage - 1) * itemsPerPage + 1}</span> to{' '}
                  <span className="font-medium">
                    {Math.min(currentPage * itemsPerPage, alertsData?.total || 0)}
                  </span>{' '}
                  of <span className="font-medium">{alertsData?.total || 0}</span> results
                </p>
              </div>
              <div>
                <nav className="relative z-0 inline-flex rounded-md shadow-sm -space-x-px">
                  <button
                    onClick={() => setCurrentPage(Math.max(1, currentPage - 1))}
                    disabled={currentPage === 1}
                    className="relative inline-flex items-center px-2 py-2 rounded-l-md border border-gray-300 bg-white text-sm font-medium text-gray-500 hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
                  >
                    Previous
                  </button>
                  {Array.from({ length: Math.min(5, totalPages) }, (_, i) => {
                    const page = i + 1;
                    return (
                      <button
                        key={page}
                        onClick={() => setCurrentPage(page)}
                        className={`relative inline-flex items-center px-4 py-2 border text-sm font-medium ${
                          currentPage === page
                            ? 'z-10 bg-blue-50 border-blue-500 text-blue-600'
                            : 'bg-white border-gray-300 text-gray-500 hover:bg-gray-50'
                        }`}
                      >
                        {page}
                      </button>
                    );
                  })}
                  <button
                    onClick={() => setCurrentPage(Math.min(totalPages, currentPage + 1))}
                    disabled={currentPage === totalPages}
                    className="relative inline-flex items-center px-2 py-2 rounded-r-md border border-gray-300 bg-white text-sm font-medium text-gray-500 hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
                  >
                    Next
                  </button>
                </nav>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Alert Details Modal */}
      {selectedAlert && (
        <AlertDetailsModal
          isOpen={isDetailsModalOpen}
          onClose={() => {
            setIsDetailsModalOpen(false);
            setSelectedAlert(null);
          }}
          alert={selectedAlert}
          deviceName={getDeviceName(selectedAlert.device_id)}
          customerName={getCustomerName(selectedAlert.customer_id)}
          onAcknowledge={() => handleAcknowledgeAlert(selectedAlert)}
          onResolve={() => handleResolveAlert(selectedAlert)}
        />
      )}
    </div>
  );
};

export default AlertsPage;
