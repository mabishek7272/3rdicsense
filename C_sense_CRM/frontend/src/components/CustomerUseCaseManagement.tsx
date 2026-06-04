// CRM Frontend - Customer Use Case Management
// Location: C_sense_CRM/frontend/src/components/CustomerUseCaseManagement.tsx

import React, { useState, useEffect } from 'react';

interface UseCase {
  usecase_id: string;
  id?: string;
  name: string;
  description: string;
  is_default: boolean;
}

interface Customer {
  _id: string;
  id?: string;
  email: string;
  organization_name: string;
  name?: string;
  assigned_usecases: string[];
}

const CustomerUseCaseManagement: React.FC = () => {
  const [customers, setCustomers] = useState<Customer[]>([]);
  const [usecases, setUsecases] = useState<UseCase[]>([]);
  const [selectedCustomer, setSelectedCustomer] = useState<string>('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string>('');

  useEffect(() => {
    fetchCustomers();
    fetchUseCases();
  }, []);

  const fetchCustomers = async () => {
    try {
      // Call CRM backend for customers with auth token
      const token = localStorage.getItem('token');
      const response = await fetch('/api/customers', {
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        }
      });
      
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
      }
      
      const data = await response.json();
      // Handle different response formats
      const customersList = data.customers || data.data || (Array.isArray(data) ? data : []);
      setCustomers(customersList);
    } catch (error) {
      console.error('Error fetching customers:', error);
      setCustomers([]); // Set empty array on error
      setError('Failed to load customers');
    }
  };

  const fetchUseCases = async () => {
    try {
      // Call local CRM backend for use cases
      const response = await fetch('/api/usecases/default', {
        method: 'GET',
        headers: {
          'Content-Type': 'application/json',
          'Accept': 'application/json'
        }
      });
      
      if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
      }
      
      const data = await response.json();
      // Handle the API response format: {"success": true, "usecases": [...]}
      const usecasesList = data.success ? (data.usecases || []) : [];
      setUsecases(usecasesList);
    } catch (error) {
      console.error('Error fetching use cases:', error);
      setUsecases([]); // Set empty array on error
      setError('Failed to load use cases');
    }
  };

  const assignUseCase = async (customerId: string, usecaseId: string) => {
    setLoading(true);
    try {
      // Call local CRM backend for use case assignment
      const response = await fetch('/api/usecases/assign', {
        method: 'POST',
        headers: { 
          'Content-Type': 'application/json',
          'Accept': 'application/json'
        },
        body: JSON.stringify({
          customer_id: customerId,
          usecase_id: usecaseId
        })
      });

      if (response.ok) {
        fetchCustomers(); // Refresh data
        alert('Use case assigned successfully!');
      } else {
        const errorData = await response.json().catch(() => ({ message: 'Unknown error' }));
        alert(`Failed to assign use case: ${errorData.message || response.statusText}`);
      }
    } catch (error) {
      console.error('Error assigning use case:', error);
      alert('Error assigning use case. Please try again.');
    }
    setLoading(false);
  };

  return (
    <div className="p-6">
      <h2 className="text-2xl font-bold mb-6">Customer Use Case Management</h2>
      
      {error && (
        <div className="mb-4 p-4 bg-red-100 border border-red-400 text-red-700 rounded">
          Error: {error}
        </div>
      )}
      
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Customer List */}
        <div className="bg-white rounded-lg shadow p-6">
          <h3 className="text-lg font-semibold mb-4">Customers</h3>
          <div className="space-y-3">
            {Array.isArray(customers) && customers.length > 0 ? (
              customers.map(customer => (
                <div 
                  key={customer._id || customer.id}
                  className={`p-3 border rounded cursor-pointer ${
                    selectedCustomer === (customer._id || customer.id) ? 'border-blue-500 bg-blue-50' : 'border-gray-200'
                  }`}
                  onClick={() => setSelectedCustomer(customer._id || customer.id || '')}
                >
                  <div className="font-medium">{customer.organization_name || customer.name || 'Unknown Organization'}</div>
                  <div className="text-sm text-gray-600">{customer.email || 'No email'}</div>
                  <div className="text-xs text-gray-500">
                    {customer.assigned_usecases?.length || 0} use cases assigned
                  </div>
                </div>
              ))
            ) : (
              <div className="text-gray-500 text-center py-4">
                {customers.length === 0 ? 'No customers found' : 'Loading customers...'}
              </div>
            )}
          </div>
        </div>

        {/* Use Case Assignment */}
        <div className="bg-white rounded-lg shadow p-6">
          <h3 className="text-lg font-semibold mb-4">Available Use Cases</h3>
          {selectedCustomer ? (
            <div className="space-y-3">
              {Array.isArray(usecases) && usecases.length > 0 ? (
                usecases.map(usecase => {
                  const customer = Array.isArray(customers) ? customers.find(c => (c._id || c.id) === selectedCustomer) : null;
                  const usecaseIdToCheck = usecase.usecase_id || usecase.id || '';
                  const isAssigned = customer?.assigned_usecases?.includes(usecaseIdToCheck);
                  
                  return (
                    <div key={usecase.usecase_id || usecase.id} className="flex items-center justify-between p-3 border rounded">
                      <div>
                        <div className="font-medium">{usecase.name || 'Unknown Use Case'}</div>
                        <div className="text-sm text-gray-600">{usecase.description || 'No description'}</div>
                        <div className="text-xs text-gray-500">
                          {usecase.is_default ? 'Default' : 'Custom'}
                        </div>
                      </div>
                      <button
                        onClick={() => {
                          const usecaseId = usecase.usecase_id || usecase.id;
                          if (usecaseId) {
                            assignUseCase(selectedCustomer, usecaseId);
                          }
                        }}
                        disabled={loading || isAssigned}
                        className={`px-4 py-2 rounded text-sm ${
                          isAssigned 
                            ? 'bg-green-100 text-green-800 cursor-not-allowed' 
                            : 'bg-blue-500 text-white hover:bg-blue-600'
                        }`}
                      >
                        {isAssigned ? 'Assigned' : 'Assign'}
                      </button>
                    </div>
                  );
                })
              ) : (
                <div className="text-gray-500 text-center py-4">
                  {usecases.length === 0 ? 'No use cases available' : 'Loading use cases...'}
                </div>
              )}
            </div>
          ) : (
            <p className="text-gray-500">Select a customer to manage use cases</p>
          )}
        </div>
      </div>
    </div>
  );
};

export default CustomerUseCaseManagement;