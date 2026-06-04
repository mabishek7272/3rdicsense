import React, { useState } from 'react';
import { toast } from 'react-hot-toast';

interface ExportDataModalProps {
  isOpen: boolean;
  onClose: () => void;
}

interface ExportConfig {
  dataType: string;
  format: string;
  dateRange: string;
  includeColumns: string[];
}

const ExportDataModal: React.FC<ExportDataModalProps> = ({ isOpen, onClose }) => {
  const [exportConfig, setExportConfig] = useState<ExportConfig>({
    dataType: 'users',
    format: 'csv',
    dateRange: 'last_30_days',
    includeColumns: ['all']
  });
  const [isExporting, setIsExporting] = useState(false);

  const dataTypeOptions = [
    { value: 'users', label: 'User Data', description: 'User profiles, registration data, and activity' },
    { value: 'footfalls', label: 'Footfall Data', description: 'Visitor tracking and location analytics' },
    { value: 'subscriptions', label: 'Subscription Data', description: 'Payment history and subscription details' },
    { value: 'analytics', label: 'Analytics Data', description: 'Usage statistics and performance metrics' },
    { value: 'reports', label: 'System Reports', description: 'Generated reports and insights' },
    { value: 'all', label: 'Complete Export', description: 'All available data (comprehensive)' }
  ];

  const formatOptions = [
    { value: 'csv', label: 'CSV', icon: '📊', description: 'Comma-separated values for spreadsheets' },
    { value: 'excel', label: 'Excel', icon: '📈', description: 'Microsoft Excel format with formatting' },
    { value: 'pdf', label: 'PDF', icon: '📄', description: 'Formatted report document' },
    { value: 'json', label: 'JSON', icon: '🔗', description: 'Raw data for API integration' }
  ];

  const dateRangeOptions = [
    { value: 'today', label: 'Today' },
    { value: 'last_7_days', label: 'Last 7 Days' },
    { value: 'last_30_days', label: 'Last 30 Days' },
    { value: 'last_3_months', label: 'Last 3 Months' },
    { value: 'last_year', label: 'Last Year' },
    { value: 'all_time', label: 'All Time' },
    { value: 'custom', label: 'Custom Range' }
  ];

  const columnOptions = {
    users: ['Email', 'Name', 'Role', 'Registration Date', 'Last Login', 'Status'],
    footfalls: ['Location', 'Timestamp', 'Device Type', 'Duration', 'User ID'],
    subscriptions: ['User Email', 'Plan Type', 'Start Date', 'End Date', 'Amount', 'Status'],
    analytics: ['Metric', 'Value', 'Date', 'Category', 'User Segment'],
    reports: ['Report Name', 'Generated Date', 'Type', 'Data Range', 'Creator'],
    all: ['All Available Columns']
  };

  const handleExport = async () => {
    setIsExporting(true);
    try {
      // Simulate export process
      await new Promise(resolve => setTimeout(resolve, 2000));
      
      // Create mock data based on selection
      const mockData = generateMockData(exportConfig);
      
      // Download the file
      downloadFile(mockData, exportConfig);
      
      toast.success(`${exportConfig.dataType} data exported successfully as ${exportConfig.format.toUpperCase()}`);
      onClose();
    } catch (error) {
      toast.error('Export failed. Please try again.');
      console.error('Export error:', error);
    } finally {
      setIsExporting(false);
    }
  };

  const generateMockData = (config: ExportConfig) => {
    const { dataType, format } = config;
    
    if (format === 'csv') {
      switch (dataType) {
        case 'users':
          return `Email,Name,Role,Registration Date,Last Login,Status
admin@csense.ai,Admin User,admin,2024-01-15,2025-08-05,active
user1@csense.ai,John Doe,user,2024-03-20,2025-08-04,active
user2@csense.ai,Jane Smith,user,2024-05-10,2025-08-03,inactive`;
        
        case 'footfalls':
          return `Location,Timestamp,Device Type,Duration,User ID
Building A - Entry,2025-08-05 09:30:00,Mobile,00:15:30,user1
Building B - Lobby,2025-08-05 10:45:00,Desktop,00:08:45,user2
Building A - Exit,2025-08-05 11:20:00,Mobile,00:02:15,user1`;
        
        default:
          return `Data Type,Value,Date,Category
${dataType},Sample Data,2025-08-05,Export`;
      }
    }
    
    return JSON.stringify({
      exportConfig: config,
      data: `Mock ${dataType} data`,
      timestamp: new Date().toISOString()
    }, null, 2);
  };

  const downloadFile = (content: string, config: ExportConfig) => {
    const blob = new Blob([content], { 
      type: config.format === 'csv' ? 'text/csv' : 'application/json' 
    });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `csense_${config.dataType}_${config.dateRange}.${config.format}`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    window.URL.revokeObjectURL(url);
  };

  const handleColumnToggle = (column: string) => {
    if (column === 'all') {
      setExportConfig(prev => ({
        ...prev,
        includeColumns: prev.includeColumns.includes('all') ? [] : ['all']
      }));
    } else {
      setExportConfig(prev => ({
        ...prev,
        includeColumns: prev.includeColumns.includes('all') 
          ? [column]
          : prev.includeColumns.includes(column)
            ? prev.includeColumns.filter(col => col !== column)
            : [...prev.includeColumns.filter(col => col !== 'all'), column]
      }));
    }
  };

  if (!isOpen) return null;

  return (
    <div 
      className="fixed inset-0 overflow-y-auto h-full w-full z-[9999] flex items-center justify-center"
      onClick={onClose}
    >
      <div 
        className="relative mx-auto p-5 border w-11/12 max-w-4xl shadow-lg rounded-md bg-white"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between mb-6">
          <h3 className="text-2xl font-semibold text-gray-900">Export Data</h3>
          <button
            onClick={onClose}
            className="text-gray-400 hover:text-gray-600 transition-colors"
          >
            <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
          {/* Data Type Selection */}
          <div>
            <h4 className="text-lg font-medium text-gray-900 mb-4">Select Data Type</h4>
            <div className="space-y-3">
              {dataTypeOptions.map((option) => (
                <label key={option.value} className="flex items-start space-x-3 cursor-pointer">
                  <input
                    type="radio"
                    name="dataType"
                    value={option.value}
                    checked={exportConfig.dataType === option.value}
                    onChange={(e) => setExportConfig(prev => ({ ...prev, dataType: e.target.value }))}
                    className="mt-1 h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300"
                  />
                  <div>
                    <div className="text-sm font-medium text-gray-900">{option.label}</div>
                    <div className="text-xs text-gray-500">{option.description}</div>
                  </div>
                </label>
              ))}
            </div>
          </div>

          {/* Export Format */}
          <div>
            <h4 className="text-lg font-medium text-gray-900 mb-4">Export Format</h4>
            <div className="grid grid-cols-2 gap-3">
              {formatOptions.map((format) => (
                <label key={format.value} className="flex items-center space-x-3 cursor-pointer">
                  <input
                    type="radio"
                    name="format"
                    value={format.value}
                    checked={exportConfig.format === format.value}
                    onChange={(e) => setExportConfig(prev => ({ ...prev, format: e.target.value }))}
                    className="h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300"
                  />
                  <div className="flex items-center space-x-2">
                    <span className="text-lg">{format.icon}</span>
                    <div>
                      <div className="text-sm font-medium text-gray-900">{format.label}</div>
                      <div className="text-xs text-gray-500">{format.description}</div>
                    </div>
                  </div>
                </label>
              ))}
            </div>
          </div>
        </div>

        {/* Date Range */}
        <div className="mt-8">
          <h4 className="text-lg font-medium text-gray-900 mb-4">Date Range</h4>
          <select
            value={exportConfig.dateRange}
            onChange={(e) => setExportConfig(prev => ({ ...prev, dateRange: e.target.value }))}
            className="block w-full pl-3 pr-10 py-2 text-base border-gray-300 focus:outline-none focus:ring-blue-500 focus:border-blue-500 sm:text-sm rounded-md"
          >
            {dateRangeOptions.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
        </div>

        {/* Column Selection */}
        {exportConfig.dataType !== 'all' && (
          <div className="mt-8">
            <h4 className="text-lg font-medium text-gray-900 mb-4">Include Columns</h4>
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
              {columnOptions[exportConfig.dataType as keyof typeof columnOptions]?.map((column) => (
                <label key={column} className="flex items-center space-x-2 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={exportConfig.includeColumns.includes('all') || exportConfig.includeColumns.includes(column)}
                    onChange={() => handleColumnToggle(column)}
                    className="h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300 rounded"
                  />
                  <span className="text-sm text-gray-700">{column}</span>
                </label>
              ))}
            </div>
          </div>
        )}

        {/* Export Preview */}
        <div className="mt-8 p-4 bg-gray-50 rounded-lg">
          <h5 className="text-sm font-medium text-gray-900 mb-2">Export Preview</h5>
          <div className="text-sm text-gray-600 space-y-1">
            <div><strong>Data Type:</strong> {dataTypeOptions.find(opt => opt.value === exportConfig.dataType)?.label}</div>
            <div><strong>Format:</strong> {exportConfig.format.toUpperCase()}</div>
            <div><strong>Date Range:</strong> {dateRangeOptions.find(opt => opt.value === exportConfig.dateRange)?.label}</div>
            <div><strong>Columns:</strong> {exportConfig.includeColumns.includes('all') ? 'All Columns' : `${exportConfig.includeColumns.length} Selected`}</div>
          </div>
        </div>

        {/* Action Buttons */}
        <div className="flex justify-end space-x-4 mt-8">
          <button
            onClick={onClose}
            className="px-4 py-2 border border-gray-300 rounded-md text-sm font-medium text-gray-700 hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500"
          >
            Cancel
          </button>
          <button
            onClick={handleExport}
            disabled={isExporting}
            className="px-6 py-2 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-blue-600 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {isExporting ? (
              <>
                <svg className="animate-spin -ml-1 mr-3 h-4 w-4 text-white inline" fill="none" viewBox="0 0 24 24">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                </svg>
                Exporting...
              </>
            ) : (
              <>
                <svg className="mr-2 h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                </svg>
                Export Data
              </>
            )}
          </button>
        </div>
      </div>
    </div>
  );
};

export default ExportDataModal;
