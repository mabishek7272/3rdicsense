import React from 'react';
import { Alert, AlertSeverity, AlertType } from '@/types';

interface AlertDetailsModalProps {
  isOpen: boolean;
  onClose: () => void;
  alert: Alert;
  deviceName: string;
  customerName: string;
  onAcknowledge: () => void;
  onResolve: () => void;
}

const AlertDetailsModal: React.FC<AlertDetailsModalProps> = ({
  isOpen,
  onClose,
  alert,
  deviceName,
  customerName,
  onAcknowledge,
  onResolve,
}) => {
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

  const getAlertTypeDisplay = (type: AlertType) => {
    return type.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
  };

  const formatDate = (dateString?: string) => {
    if (!dateString) return 'N/A';
    return new Date(dateString).toLocaleString();
  };

  const getSeverityColor = (severity: AlertSeverity) => {
    const colorConfig = {
      [AlertSeverity.LOW]: 'text-green-600',
      [AlertSeverity.MEDIUM]: 'text-yellow-600',
      [AlertSeverity.HIGH]: 'text-orange-600',
      [AlertSeverity.CRITICAL]: 'text-red-600',
    };
    return colorConfig[severity];
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 bg-gray-600 bg-opacity-50 overflow-y-auto h-full w-full z-50">
      <div className="relative top-20 mx-auto p-5 border w-11/12 md:w-3/4 lg:w-2/3 shadow-lg rounded-md bg-white">
        <div className="flex items-center justify-between border-b pb-3">
          <h3 className="text-lg font-semibold text-gray-900">Alert Details</h3>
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
          {/* Alert Header */}
          <div className="flex items-start justify-between mb-6">
            <div className="flex-1">
              <div className="flex items-center space-x-3 mb-2">
                <h2 className="text-2xl font-bold text-gray-900">
                  {getAlertTypeDisplay(alert.type)}
                </h2>
                {getSeverityBadge(alert.severity)}
              </div>
              <p className="text-gray-600 text-lg">{alert.message}</p>
            </div>
            <div className="flex flex-col items-end space-y-2">
              <div className={`text-4xl font-bold ${getSeverityColor(alert.severity)}`}>
                <svg className="w-12 h-12" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-2.5L13.732 4c-.77-.833-1.964-.833-2.732 0L3.732 16.5c-.77.833.192 2.5 1.732 2.5z" />
                </svg>
              </div>
            </div>
          </div>

          {/* Status Banner */}
          <div className={`mb-6 p-4 rounded-lg ${
            alert.resolved 
              ? 'bg-green-50 border border-green-200' 
              : alert.acknowledged 
                ? 'bg-yellow-50 border border-yellow-200'
                : 'bg-red-50 border border-red-200'
          }`}>
            <div className="flex items-center">
              <div className="flex-shrink-0">
                {alert.resolved ? (
                  <svg className="h-5 w-5 text-green-400" fill="currentColor" viewBox="0 0 20 20">
                    <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm3.707-9.293a1 1 0 00-1.414-1.414L9 10.586 7.707 9.293a1 1 0 00-1.414 1.414l2 2a1 1 0 001.414 0l4-4z" clipRule="evenodd" />
                  </svg>
                ) : alert.acknowledged ? (
                  <svg className="h-5 w-5 text-yellow-400" fill="currentColor" viewBox="0 0 20 20">
                    <path fillRule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7-4a1 1 0 11-2 0 1 1 0 012 0zM9 9a1 1 0 000 2v3a1 1 0 001 1h1a1 1 0 100-2v-3a1 1 0 00-1-1H9z" clipRule="evenodd" />
                  </svg>
                ) : (
                  <svg className="h-5 w-5 text-red-400" fill="currentColor" viewBox="0 0 20 20">
                    <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z" clipRule="evenodd" />
                  </svg>
                )}
              </div>
              <div className="ml-3">
                <h3 className={`text-sm font-medium ${
                  alert.resolved ? 'text-green-800' : 
                  alert.acknowledged ? 'text-yellow-800' : 'text-red-800'
                }`}>
                  {alert.resolved ? 'Alert Resolved' : 
                   alert.acknowledged ? 'Alert Acknowledged' : 'New Alert - Requires Attention'}
                </h3>
                <div className={`mt-1 text-sm ${
                  alert.resolved ? 'text-green-700' : 
                  alert.acknowledged ? 'text-yellow-700' : 'text-red-700'
                }`}>
                  {alert.resolved 
                    ? `Resolved by ${alert.resolved_by || 'System'} on ${formatDate(alert.resolved_at)}`
                    : alert.acknowledged 
                      ? `Acknowledged by ${alert.acknowledged_by || 'System'} on ${formatDate(alert.acknowledged_at)}`
                      : 'This alert has not been acknowledged yet and requires immediate attention.'
                  }
                </div>
              </div>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Basic Information */}
            <div className="card">
              <h3 className="text-lg font-medium text-gray-900 mb-4">Alert Information</h3>
              <dl className="space-y-3">
                <div>
                  <dt className="text-sm font-medium text-gray-500">Alert ID</dt>
                  <dd className="text-sm text-gray-900 font-mono">{alert.id}</dd>
                </div>
                <div>
                  <dt className="text-sm font-medium text-gray-500">Type</dt>
                  <dd className="text-sm text-gray-900">{getAlertTypeDisplay(alert.type)}</dd>
                </div>
                <div>
                  <dt className="text-sm font-medium text-gray-500">Severity</dt>
                  <dd className="text-sm text-gray-900">{getSeverityBadge(alert.severity)}</dd>
                </div>
                <div>
                  <dt className="text-sm font-medium text-gray-500">Message</dt>
                  <dd className="text-sm text-gray-900">{alert.message}</dd>
                </div>
                <div>
                  <dt className="text-sm font-medium text-gray-500">Timestamp</dt>
                  <dd className="text-sm text-gray-900">{formatDate(alert.timestamp)}</dd>
                </div>
              </dl>
            </div>

            {/* Device & Customer Information */}
            <div className="card">
              <h3 className="text-lg font-medium text-gray-900 mb-4">Source Information</h3>
              <dl className="space-y-3">
                <div>
                  <dt className="text-sm font-medium text-gray-500">Device</dt>
                  <dd className="text-sm text-gray-900">{deviceName}</dd>
                </div>
                <div>
                  <dt className="text-sm font-medium text-gray-500">Device ID</dt>
                  <dd className="text-sm text-gray-900 font-mono">{alert.device_id}</dd>
                </div>
                <div>
                  <dt className="text-sm font-medium text-gray-500">Customer</dt>
                  <dd className="text-sm text-gray-900">{customerName}</dd>
                </div>
                <div>
                  <dt className="text-sm font-medium text-gray-500">Customer ID</dt>
                  <dd className="text-sm text-gray-900 font-mono">{alert.customer_id}</dd>
                </div>
              </dl>
            </div>

            {/* Media & Evidence */}
            {(alert.snapshot_url || alert.video_url) && (
              <div className="card lg:col-span-2">
                <h3 className="text-lg font-medium text-gray-900 mb-4">Evidence</h3>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {alert.snapshot_url && (
                    <div>
                      <dt className="text-sm font-medium text-gray-500 mb-2">Snapshot</dt>
                      <div className="border rounded-lg overflow-hidden">
                        <img 
                          src={alert.snapshot_url} 
                          alt="Alert snapshot"
                          className="w-full h-48 object-cover"
                          onError={(e) => {
                            const target = e.target as HTMLImageElement;
                            target.src = 'data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iMzAwIiBoZWlnaHQ9IjIwMCIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj48cmVjdCB3aWR0aD0iMzAwIiBoZWlnaHQ9IjIwMCIgZmlsbD0iI2Y3ZjdmNyIvPjx0ZXh0IHg9IjUwJSIgeT0iNTAlIiBkb21pbmFudC1iYXNlbGluZT0iY2VudHJhbCIgdGV4dC1hbmNob3I9Im1pZGRsZSIgZmlsbD0iIzk5OTk5OSI+SW1hZ2UgdW5hdmFpbGFibGU8L3RleHQ+PC9zdmc+';
                          }}
                        />
                      </div>
                      <a 
                        href={alert.snapshot_url} 
                        target="_blank" 
                        rel="noopener noreferrer"
                        className="mt-2 inline-flex items-center text-sm text-blue-600 hover:text-blue-800"
                      >
                        <svg className="mr-1 h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" />
                        </svg>
                        View Full Size
                      </a>
                    </div>
                  )}
                  
                  {alert.video_url && (
                    <div>
                      <dt className="text-sm font-medium text-gray-500 mb-2">Video</dt>
                      <div className="border rounded-lg overflow-hidden">
                        <video 
                          controls 
                          className="w-full h-48"
                          poster={alert.snapshot_url}
                        >
                          <source src={alert.video_url} type="video/mp4" />
                          Your browser does not support the video tag.
                        </video>
                      </div>
                      <a 
                        href={alert.video_url} 
                        target="_blank" 
                        rel="noopener noreferrer"
                        className="mt-2 inline-flex items-center text-sm text-blue-600 hover:text-blue-800"
                      >
                        <svg className="mr-1 h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                        </svg>
                        Download Video
                      </a>
                    </div>
                  )}
                </div>
              </div>
            )}

            {/* Metadata */}
            {alert.metadata && Object.keys(alert.metadata).length > 0 && (
              <div className="card lg:col-span-2">
                <h3 className="text-lg font-medium text-gray-900 mb-4">Additional Information</h3>
                <div className="bg-gray-50 rounded-lg p-3">
                  <pre className="text-sm text-gray-700 whitespace-pre-wrap">
                    {JSON.stringify(alert.metadata, null, 2)}
                  </pre>
                </div>
              </div>
            )}

            {/* System Information */}
            <div className="card lg:col-span-2">
              <h3 className="text-lg font-medium text-gray-900 mb-4">System Information</h3>
              <dl className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <dt className="text-sm font-medium text-gray-500">Created</dt>
                  <dd className="text-sm text-gray-900">{formatDate(alert.created_at)}</dd>
                </div>
                <div>
                  <dt className="text-sm font-medium text-gray-500">Last Updated</dt>
                  <dd className="text-sm text-gray-900">{formatDate(alert.updated_at)}</dd>
                </div>
                {alert.acknowledged && (
                  <>
                    <div>
                      <dt className="text-sm font-medium text-gray-500">Acknowledged By</dt>
                      <dd className="text-sm text-gray-900">{alert.acknowledged_by || 'System'}</dd>
                    </div>
                    <div>
                      <dt className="text-sm font-medium text-gray-500">Acknowledged At</dt>
                      <dd className="text-sm text-gray-900">{formatDate(alert.acknowledged_at)}</dd>
                    </div>
                  </>
                )}
                {alert.resolved && (
                  <>
                    <div>
                      <dt className="text-sm font-medium text-gray-500">Resolved By</dt>
                      <dd className="text-sm text-gray-900">{alert.resolved_by || 'System'}</dd>
                    </div>
                    <div>
                      <dt className="text-sm font-medium text-gray-500">Resolved At</dt>
                      <dd className="text-sm text-gray-900">{formatDate(alert.resolved_at)}</dd>
                    </div>
                  </>
                )}
              </dl>
            </div>
          </div>

          {/* Action Buttons */}
          <div className="flex justify-between mt-6 pt-6 border-t">
            <div className="flex space-x-3">
              {!alert.acknowledged && (
                <button
                  onClick={onAcknowledge}
                  className="btn-secondary"
                >
                  <svg className="mr-2 h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                  </svg>
                  Acknowledge
                </button>
              )}
              {!alert.resolved && (
                <button
                  onClick={onResolve}
                  className="btn-primary"
                >
                  <svg className="mr-2 h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                  </svg>
                  Resolve
                </button>
              )}
            </div>
            <button
              onClick={onClose}
              className="btn-secondary"
            >
              Close
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

export default AlertDetailsModal;
