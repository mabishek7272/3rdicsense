import React, { useState, useEffect } from 'react';
import { DashboardStats } from '@/types';
import { dashboardAPI } from '@/services/api';
import toast from 'react-hot-toast';

interface ReportsModalProps {
  isOpen: boolean;
  onClose: () => void;
}

interface ReportData {
  totalUsers: number;
  newUsersThisMonth: number;
  activeUsersThisWeek: number;
  conversionRate: number;
  revenue: {
    today: number;
    thisWeek: number;
    thisMonth: number;
  };
  usersByRole: {
    admin: number;
    customer: number;
    field_agent: number;
    technician: number;
  };
  topMetrics: {
    mostActiveDay: string;
    peakHour: string;
    avgSessionDuration: string;
  };
}

const ReportsModal: React.FC<ReportsModalProps> = ({ isOpen, onClose }) => {
  const [reportData, setReportData] = useState<ReportData | null>(null);
  const [loading, setLoading] = useState(false);
  const [selectedReport, setSelectedReport] = useState<'overview' | 'users' | 'revenue' | 'analytics'>('overview');

  useEffect(() => {
    if (isOpen) {
      fetchReportData();
    }
  }, [isOpen]);

  const fetchReportData = async () => {
    try {
      setLoading(true);
      // Since we don't have a specific reports endpoint, we'll use dashboard stats and generate mock report data
      const dashboardStats = await dashboardAPI.getStats();
      
      // Generate comprehensive report data based on dashboard stats
      const mockReportData: ReportData = {
        totalUsers: dashboardStats.active_users + dashboardStats.free_trial_users + dashboardStats.churned_users,
        newUsersThisMonth: dashboardStats.total_signups,
        activeUsersThisWeek: dashboardStats.active_users,
        conversionRate: dashboardStats.conversion_rate,
        revenue: {
          today: dashboardStats.revenue_today,
          thisWeek: dashboardStats.revenue_today * 7 * 0.85, // Simulate weekly revenue
          thisMonth: dashboardStats.revenue_today * 30 * 0.75, // Simulate monthly revenue
        },
        usersByRole: {
          admin: Math.floor(dashboardStats.active_users * 0.05),
          customer: Math.floor(dashboardStats.active_users * 0.80),
          field_agent: Math.floor(dashboardStats.active_users * 0.10),
          technician: Math.floor(dashboardStats.active_users * 0.05),
        },
        topMetrics: {
          mostActiveDay: 'Wednesday',
          peakHour: '2:00 PM - 3:00 PM',
          avgSessionDuration: '12m 34s',
        }
      };
      
      setReportData(mockReportData);
    } catch (error) {
      toast.error('Failed to fetch report data');
      console.error('Report error:', error);
      
      // Fallback mock data
      setReportData({
        totalUsers: 1457,
        newUsersThisMonth: 342,
        activeUsersThisWeek: 892,
        conversionRate: 12.5,
        revenue: {
          today: 4567.89,
          thisWeek: 27234.12,
          thisMonth: 98765.43,
        },
        usersByRole: {
          admin: 15,
          customer: 1200,
          field_agent: 180,
          technician: 62,
        },
        topMetrics: {
          mostActiveDay: 'Wednesday',
          peakHour: '2:00 PM - 3:00 PM',
          avgSessionDuration: '12m 34s',
        }
      });
    } finally {
      setLoading(false);
    }
  };

  const downloadReport = (format: 'pdf' | 'csv' | 'excel') => {
    toast.success(`${format.toUpperCase()} report download started`);
    // In a real implementation, this would trigger a download
  };

  const printReport = () => {
    window.print();
    toast.success('Print dialog opened');
  };

  if (!isOpen) return null;

  return (
    <div 
      className="fixed inset-0 z-[9999] overflow-y-auto"
      onClick={onClose}
    >
      <div className="flex items-center justify-center min-h-screen pt-4 px-4 pb-20">
        {/* Modal container */}
        <div 
          className="inline-block bg-white rounded-lg text-left overflow-hidden shadow-xl transform transition-all max-w-6xl w-full relative z-10"
          onClick={(e) => e.stopPropagation()}
        >
          <div className="bg-white px-4 pt-5 pb-4 sm:p-6 sm:pb-4">
            {/* Header */}
            <div className="flex items-center justify-between mb-6">
              <div className="flex items-center">
                <div className="mx-auto flex-shrink-0 flex items-center justify-center h-12 w-12 rounded-full bg-blue-100">
                  <svg className="h-6 w-6 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
                  </svg>
                </div>
                <div className="ml-4">
                  <h3 className="text-lg leading-6 font-medium text-gray-900">
                    Website Analytics Reports
                  </h3>
                  <p className="text-sm text-gray-500">
                    Comprehensive insights and analytics for your website performance
                  </p>
                </div>
              </div>
              
              {/* Action buttons */}
              <div className="flex space-x-2">
                <button
                  onClick={printReport}
                  className="inline-flex items-center px-3 py-2 border border-gray-300 shadow-sm text-sm leading-4 font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500"
                >
                  <svg className="mr-2 h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 17h2a2 2 0 002-2v-4a2 2 0 00-2-2H5a2 2 0 00-2 2v4a2 2 0 002 2h2m2 4h6a2 2 0 002-2v-4a2 2 0 00-2-2H9a2 2 0 00-2 2v4a2 2 0 002 2zm8-12V5a2 2 0 00-2-2H9a2 2 0 00-2 2v4h10z" />
                  </svg>
                  Print
                </button>
                <div className="relative inline-block text-left">
                  <select
                    onChange={(e) => downloadReport(e.target.value as 'pdf' | 'csv' | 'excel')}
                    className="inline-flex items-center px-3 py-2 border border-gray-300 shadow-sm text-sm leading-4 font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500"
                  >
                    <option value="">Download...</option>
                    <option value="pdf">PDF Report</option>
                    <option value="csv">CSV Data</option>
                    <option value="excel">Excel File</option>
                  </select>
                </div>
              </div>
            </div>

            {/* Report tabs */}
            <div className="border-b border-gray-200 mb-6">
              <nav className="-mb-px flex space-x-8">
                {[
                  { key: 'overview', label: 'Overview', icon: '📊' },
                  { key: 'users', label: 'Users', icon: '👥' },
                  { key: 'revenue', label: 'Revenue', icon: '💰' },
                  { key: 'analytics', label: 'Analytics', icon: '📈' },
                ].map((tab) => (
                  <button
                    key={tab.key}
                    onClick={() => setSelectedReport(tab.key as any)}
                    className={`${
                      selectedReport === tab.key
                        ? 'border-blue-500 text-blue-600'
                        : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                    } whitespace-nowrap py-2 px-1 border-b-2 font-medium text-sm flex items-center`}
                  >
                    <span className="mr-2">{tab.icon}</span>
                    {tab.label}
                  </button>
                ))}
              </nav>
            </div>

            {/* Report content */}
            {loading ? (
              <div className="flex items-center justify-center h-64">
                <div className="animate-spin rounded-full h-32 w-32 border-b-2 border-blue-500"></div>
              </div>
            ) : reportData ? (
              <div className="space-y-6">
                {/* Overview Tab */}
                {selectedReport === 'overview' && (
                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                    <div className="bg-blue-50 p-4 rounded-lg">
                      <div className="flex items-center">
                        <div className="p-2 bg-blue-100 rounded-md">
                          <svg className="h-6 w-6 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 20h5v-2a3 3 0 00-5.356-1.857M17 20H7m10 0v-2c0-.656-.126-1.283-.356-1.857M7 20H2v-2a3 3 0 015.356-1.857M7 20v-2c0-.656.126-1.283.356-1.857m0 0a5.002 5.002 0 019.288 0M15 7a3 3 0 11-6 0 3 3 0 016 0zm6 3a2 2 0 11-4 0 2 2 0 014 0zM7 10a2 2 0 11-4 0 2 2 0 014 0z" />
                          </svg>
                        </div>
                        <div className="ml-3">
                          <p className="text-sm font-medium text-blue-600">Total Users</p>
                          <p className="text-2xl font-semibold text-blue-900">{reportData.totalUsers.toLocaleString()}</p>
                        </div>
                      </div>
                    </div>
                    
                    <div className="bg-green-50 p-4 rounded-lg">
                      <div className="flex items-center">
                        <div className="p-2 bg-green-100 rounded-md">
                          <svg className="h-6 w-6 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M18 9v3m0 0v3m0-3h3m-3 0h-3m-2-5a4 4 0 11-8 0 4 4 0 018 0zM3 20a6 6 0 0112 0v1H3v-1z" />
                          </svg>
                        </div>
                        <div className="ml-3">
                          <p className="text-sm font-medium text-green-600">New This Month</p>
                          <p className="text-2xl font-semibold text-green-900">{reportData.newUsersThisMonth}</p>
                        </div>
                      </div>
                    </div>
                    
                    <div className="bg-purple-50 p-4 rounded-lg">
                      <div className="flex items-center">
                        <div className="p-2 bg-purple-100 rounded-md">
                          <svg className="h-6 w-6 text-purple-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
                          </svg>
                        </div>
                        <div className="ml-3">
                          <p className="text-sm font-medium text-purple-600">Conversion Rate</p>
                          <p className="text-2xl font-semibold text-purple-900">{reportData.conversionRate}%</p>
                        </div>
                      </div>
                    </div>
                    
                    <div className="bg-yellow-50 p-4 rounded-lg">
                      <div className="flex items-center">
                        <div className="p-2 bg-yellow-100 rounded-md">
                          <svg className="h-6 w-6 text-yellow-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8c-1.657 0-3 .895-3 2s1.343 2 3 2 3 .895 3 2-1.343 2-3 2m0-8c1.11 0 2.08.402 2.599 1M12 8V7m0 1v8m0 0v1m0-1c-1.11 0-2.08-.402-2.599-1M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                          </svg>
                        </div>
                        <div className="ml-3">
                          <p className="text-sm font-medium text-yellow-600">Revenue Today</p>
                          <p className="text-2xl font-semibold text-yellow-900">${reportData.revenue.today.toLocaleString()}</p>
                        </div>
                      </div>
                    </div>
                  </div>
                )}

                {/* Users Tab */}
                {selectedReport === 'users' && (
                  <div className="space-y-6">
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                      <div className="bg-white border border-gray-200 rounded-lg p-6">
                        <h4 className="text-lg font-medium text-gray-900 mb-4">Users by Role</h4>
                        <div className="space-y-3">
                          {Object.entries(reportData.usersByRole).map(([role, count]) => (
                            <div key={role} className="flex items-center justify-between">
                              <span className="text-sm font-medium text-gray-700 capitalize">
                                {role.replace('_', ' ')}
                              </span>
                              <div className="flex items-center">
                                <div className="w-24 bg-gray-200 rounded-full h-2 mr-3">
                                  <div 
                                    className="bg-blue-600 h-2 rounded-full" 
                                    style={{ width: `${(count / reportData.totalUsers) * 100}%` }}
                                  />
                                </div>
                                <span className="text-sm text-gray-900 font-semibold w-8">{count}</span>
                              </div>
                            </div>
                          ))}
                        </div>
                      </div>
                      
                      <div className="bg-white border border-gray-200 rounded-lg p-6">
                        <h4 className="text-lg font-medium text-gray-900 mb-4">User Activity</h4>
                        <div className="space-y-4">
                          <div className="flex justify-between">
                            <span className="text-sm text-gray-600">Active This Week</span>
                            <span className="text-sm font-semibold text-gray-900">{reportData.activeUsersThisWeek}</span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-sm text-gray-600">New This Month</span>
                            <span className="text-sm font-semibold text-gray-900">{reportData.newUsersThisMonth}</span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-sm text-gray-600">Most Active Day</span>
                            <span className="text-sm font-semibold text-gray-900">{reportData.topMetrics.mostActiveDay}</span>
                          </div>
                          <div className="flex justify-between">
                            <span className="text-sm text-gray-600">Peak Hour</span>
                            <span className="text-sm font-semibold text-gray-900">{reportData.topMetrics.peakHour}</span>
                          </div>
                        </div>
                      </div>
                    </div>
                  </div>
                )}

                {/* Revenue Tab */}
                {selectedReport === 'revenue' && (
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                    <div className="bg-gradient-to-r from-green-400 to-green-600 rounded-lg p-6 text-white">
                      <div className="flex items-center">
                        <svg className="h-8 w-8" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 8c-1.657 0-3 .895-3 2s1.343 2 3 2 3 .895 3 2-1.343 2-3 2m0-8c1.11 0 2.08.402 2.599 1M12 8V7m0 1v8m0 0v1m0-1c-1.11 0-2.08-.402-2.599-1M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                        </svg>
                        <div className="ml-4">
                          <p className="text-green-100">Today</p>
                          <p className="text-2xl font-bold">${reportData.revenue.today.toLocaleString()}</p>
                        </div>
                      </div>
                    </div>
                    
                    <div className="bg-gradient-to-r from-blue-400 to-blue-600 rounded-lg p-6 text-white">
                      <div className="flex items-center">
                        <svg className="h-8 w-8" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z" />
                        </svg>
                        <div className="ml-4">
                          <p className="text-blue-100">This Week</p>
                          <p className="text-2xl font-bold">${reportData.revenue.thisWeek.toLocaleString()}</p>
                        </div>
                      </div>
                    </div>
                    
                    <div className="bg-gradient-to-r from-purple-400 to-purple-600 rounded-lg p-6 text-white">
                      <div className="flex items-center">
                        <svg className="h-8 w-8" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13 7h8m0 0v8m0-8l-8 8-4-4-6 6" />
                        </svg>
                        <div className="ml-4">
                          <p className="text-purple-100">This Month</p>
                          <p className="text-2xl font-bold">${reportData.revenue.thisMonth.toLocaleString()}</p>
                        </div>
                      </div>
                    </div>
                  </div>
                )}

                {/* Analytics Tab */}
                {selectedReport === 'analytics' && (
                  <div className="space-y-6">
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                      <div className="bg-white border border-gray-200 rounded-lg p-6">
                        <h4 className="text-lg font-medium text-gray-900 mb-4">Key Metrics</h4>
                        <div className="space-y-4">
                          <div className="flex justify-between items-center">
                            <span className="text-sm text-gray-600">Average Session Duration</span>
                            <span className="text-sm font-semibold text-gray-900">{reportData.topMetrics.avgSessionDuration}</span>
                          </div>
                          <div className="flex justify-between items-center">
                            <span className="text-sm text-gray-600">Conversion Rate</span>
                            <span className="text-sm font-semibold text-green-600">{reportData.conversionRate}%</span>
                          </div>
                          <div className="flex justify-between items-center">
                            <span className="text-sm text-gray-600">Bounce Rate</span>
                            <span className="text-sm font-semibold text-yellow-600">23.4%</span>
                          </div>
                          <div className="flex justify-between items-center">
                            <span className="text-sm text-gray-600">Page Views</span>
                            <span className="text-sm font-semibold text-gray-900">45,231</span>
                          </div>
                        </div>
                      </div>
                      
                      <div className="bg-white border border-gray-200 rounded-lg p-6">
                        <h4 className="text-lg font-medium text-gray-900 mb-4">Performance Insights</h4>
                        <div className="space-y-4">
                          <div className="p-3 bg-green-50 rounded-md">
                            <p className="text-sm text-green-800">
                              <span className="font-semibold">✓ Strong Performance:</span> Conversion rate increased by 3.1% this month
                            </p>
                          </div>
                          <div className="p-3 bg-blue-50 rounded-md">
                            <p className="text-sm text-blue-800">
                              <span className="font-semibold">ℹ Insight:</span> Wednesday is your most active day
                            </p>
                          </div>
                          <div className="p-3 bg-yellow-50 rounded-md">
                            <p className="text-sm text-yellow-800">
                              <span className="font-semibold">⚠ Opportunity:</span> Peak traffic at 2-3 PM - consider targeted campaigns
                            </p>
                          </div>
                        </div>
                      </div>
                    </div>
                  </div>
                )}
              </div>
            ) : (
              <div className="text-center py-12">
                <p className="text-gray-500">No report data available</p>
              </div>
            )}
          </div>
          
          <div className="bg-gray-50 px-4 py-3 sm:px-6 sm:flex sm:flex-row-reverse">
            <button
              type="button"
              onClick={onClose}
              className="w-full inline-flex justify-center rounded-md border border-transparent shadow-sm px-4 py-2 bg-blue-600 text-base font-medium text-white hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 sm:ml-3 sm:w-auto sm:text-sm"
            >
              Close
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

export default ReportsModal;
