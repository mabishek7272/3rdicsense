import React, { useState } from 'react';
import { useQuery, useMutation } from 'react-query';
import { toast } from 'react-hot-toast';
import { resellerAPI, customerAPI } from '@/services/api';
import { Reseller, Customer } from '@/types';

interface AssignCustomerModalProps {
  isOpen: boolean;
  onClose: () => void;
  reseller: Reseller;
  onCustomerAssigned: () => void;
}

const AssignCustomerModal: React.FC<AssignCustomerModalProps> = ({
  isOpen,
  onClose,
  reseller,
  onCustomerAssigned,
}) => {
  const [selectedCustomers, setSelectedCustomers] = useState<string[]>([]);
  const [searchTerm, setSearchTerm] = useState('');

  // Fetch all customers (excluding admin@csense.ai)
  const { data: customersData, isLoading } = useQuery(
    ['customers-for-assignment', searchTerm],
    () => customerAPI.getCustomers(1, 100, { search: searchTerm || undefined }),
    {
      enabled: isOpen,
      select: (data) => ({
        ...data,
        items: data.items.filter(customer => customer.email !== 'admin@csense.ai')
      })
    }
  );

  const assignMutation = useMutation(
    ({ customerId, action }: { customerId: string; action: 'assign' | 'unassign' }) => {
      return action === 'assign' 
        ? resellerAPI.assignCustomer(reseller.id, customerId)
        : resellerAPI.unassignCustomer(reseller.id, customerId);
    },
    {
      onSuccess: (_, { action }) => {
        toast.success(`Customer ${action === 'assign' ? 'assigned' : 'unassigned'} successfully`);
        onCustomerAssigned();
      },
      onError: (error: any) => {
        toast.error(error.response?.data?.detail || 'Failed to update customer assignment');
      },
    }
  );

  const handleCustomerToggle = (customerId: string, isCurrentlyAssigned: boolean) => {
    const action = isCurrentlyAssigned ? 'unassign' : 'assign';
    assignMutation.mutate({ customerId, action });
  };

  const handleClose = () => {
    setSelectedCustomers([]);
    setSearchTerm('');
    onClose();
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 bg-gray-600 bg-opacity-50 overflow-y-auto h-full w-full z-50">
      <div className="relative top-20 mx-auto p-5 border w-full max-w-4xl shadow-lg rounded-md bg-white">
        <div className="flex items-center justify-between mb-4">
          <div>
            <h3 className="text-lg font-medium text-gray-900">Assign Customers</h3>
            <p className="text-sm text-gray-500">Manage customer assignments for {reseller.name}</p>
          </div>
          <button
            onClick={handleClose}
            className="text-gray-400 hover:text-gray-600"
          >
            <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        <div className="mb-4">
          <label htmlFor="search" className="block text-sm font-medium text-gray-700 mb-2">
            Search Customers
          </label>
          <input
            type="text"
            id="search"
            placeholder="Search by name, email, or organization..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="block w-full border-gray-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500 sm:text-sm"
          />
        </div>

        <div className="max-h-96 overflow-y-auto border border-gray-200 rounded-md">
          {isLoading ? (
            <div className="flex justify-center items-center py-8">
              <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
              <span className="ml-2 text-gray-500">Loading customers...</span>
            </div>
          ) : customersData?.items?.length === 0 ? (
            <div className="text-center py-8 text-gray-500">
              No customers found
            </div>
          ) : (
            <div className="divide-y divide-gray-200">
              {customersData?.items?.map((customer) => {
                // Check if customer is assigned to this reseller (you might need to add this field to the API)
                const isAssigned = false; // This should come from the API response
                
                return (
                  <div key={customer.id} className="p-4 hover:bg-gray-50">
                    <div className="flex items-center justify-between">
                      <div className="flex-1">
                        <div className="flex items-center">
                          <div className="flex-1">
                            <h4 className="text-sm font-medium text-gray-900">{customer.name}</h4>
                            <p className="text-sm text-gray-500">{customer.email}</p>
                            <p className="text-xs text-gray-400">{customer.organization}</p>
                          </div>
                          <div className="ml-4 text-right">
                            <div className="text-sm text-gray-900">{customer.device_count} devices</div>
                            <div className="text-xs text-gray-500">{customer.total_alerts} alerts</div>
                          </div>
                        </div>
                      </div>
                      <div className="ml-4">
                        <button
                          onClick={() => handleCustomerToggle(customer.id, isAssigned)}
                          disabled={assignMutation.isLoading}
                          className={`inline-flex items-center px-3 py-1 rounded-full text-xs font-medium transition-colors ${
                            isAssigned
                              ? 'bg-red-100 text-red-800 hover:bg-red-200'
                              : 'bg-green-100 text-green-800 hover:bg-green-200'
                          } disabled:opacity-50 disabled:cursor-not-allowed`}
                        >
                          {assignMutation.isLoading ? (
                            <svg className="animate-spin h-3 w-3 mr-1" fill="none" viewBox="0 0 24 24">
                              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                            </svg>
                          ) : (
                            <svg className="h-3 w-3 mr-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                              <path 
                                strokeLinecap="round" 
                                strokeLinejoin="round" 
                                strokeWidth={2} 
                                d={isAssigned ? "M6 18L18 6M6 6l12 12" : "M12 6v6m0 0v6m0-6h6m-6 0H6"} 
                              />
                            </svg>
                          )}
                          {isAssigned ? 'Unassign' : 'Assign'}
                        </button>
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        <div className="flex justify-end space-x-3 pt-4 border-t border-gray-200">
          <button
            type="button"
            onClick={handleClose}
            className="btn-secondary"
          >
            Close
          </button>
        </div>
      </div>
    </div>
  );
};

export default AssignCustomerModal;