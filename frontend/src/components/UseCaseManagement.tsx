/**
 * Enhanced Use Case Management Component
 * Backend Reference: usecase_service.py, api_routes.py (Use Case Management Routes)
 */

import React, { useState, useEffect } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from './ui/card';
import { Button } from './ui/button';
import { Input } from './ui/input';
import { Label } from './ui/label';
import { Textarea } from './ui/textarea';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger } from './ui/dialog';
import { Badge } from './ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from './ui/tabs';
import { Plus, Zap, Shield, Crown, Settings } from 'lucide-react';
import { toast } from 'sonner';

interface UseCase {
  _id: string;
  usecase_id: string;
  name: string;
  description: string;
  is_default: boolean;
  model_class: string;
  created_at: string;
  updated_at: string;
}

interface UseCaseAssignment {
  _id: string;
  user_id: string;
  usecase_id: string;
  assigned_by_crm: boolean;
  assigned_at: string;
  is_active: boolean;
}

const UseCaseManagement: React.FC = () => {
  const [defaultUseCases, setDefaultUseCases] = useState<UseCase[]>([]);
  const [userUseCases, setUserUseCases] = useState<UseCase[]>([]);
  const [assignments, setAssignments] = useState<UseCaseAssignment[]>([]);
  const [isCreateModalOpen, setIsCreateModalOpen] = useState(false);
  const [loading, setLoading] = useState(false);

  // Form state for creating custom use case
  const [formData, setFormData] = useState({
    usecase_id: '',
    name: '',
    description: '',
    model_class: 'CustomModel'
  });

  const currentUser = JSON.parse(localStorage.getItem('user') || '{}');
  const token = localStorage.getItem('token');

  useEffect(() => {
    fetchDefaultUseCases();
    fetchUserUseCases();
    fetchAssignments();
  }, []);

  const fetchDefaultUseCases = async () => {
    try {
      const response = await fetch('/api/usecases/default', {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      const data = await response.json();
      if (data.success) {
        setDefaultUseCases(data.data);
      }
    } catch (error) {
      console.error('Error fetching default use cases:', error);
    }
  };

  const fetchUserUseCases = async () => {
    try {
      const response = await fetch(`/api/usecases/available/${currentUser.id}`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      const data = await response.json();
      if (data.success) {
        setUserUseCases(data.data);
      }
    } catch (error) {
      console.error('Error fetching user use cases:', error);
    }
  };

  const fetchAssignments = async () => {
    try {
      const response = await fetch(`/api/usecases/assignments/${currentUser.id}`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      const data = await response.json();
      if (data.success) {
        setAssignments(data.data);
      }
    } catch (error) {
      console.error('Error fetching assignments:', error);
    }
  };

  const handleCreateCustomUseCase = async () => {
    setLoading(true);
    try {
      const response = await fetch('/api/usecases/create', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify(formData)
      });

      const data = await response.json();
      if (data.success) {
        toast.success('Custom use case created successfully');
        setIsCreateModalOpen(false);
        resetForm();
        
        // Auto-assign to current user
        await assignUseCaseToUser(formData.usecase_id);
        
        fetchUserUseCases();
        fetchAssignments();
      } else {
        toast.error(data.error || 'Failed to create use case');
      }
    } catch (error) {
      toast.error('Error creating use case');
    } finally {
      setLoading(false);
    }
  };

  const assignUseCaseToUser = async (usecaseId: string) => {
    try {
      const response = await fetch('/api/usecases/assign', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify({
          user_id: currentUser.id,
          usecase_id: usecaseId,
          assigned_by_crm: false
        })
      });

      const data = await response.json();
      if (data.success) {
        toast.success('Use case assigned successfully');
        fetchAssignments();
      }
    } catch (error) {
      console.error('Error assigning use case:', error);
    }
  };

  const revokeUseCaseAssignment = async (usecaseId: string) => {
    if (!confirm('Are you sure you want to revoke this use case assignment?')) return;

    try {
      const response = await fetch(`/api/usecases/revoke/${currentUser.id}/${usecaseId}`, {
        method: 'DELETE',
        headers: { 'Authorization': `Bearer ${token}` }
      });

      const data = await response.json();
      if (data.success) {
        toast.success('Use case assignment revoked');
        fetchAssignments();
        fetchUserUseCases();
      } else {
        toast.error(data.error || 'Failed to revoke assignment');
      }
    } catch (error) {
      toast.error('Error revoking assignment');
    }
  };

  const resetForm = () => {
    setFormData({
      usecase_id: '',
      name: '',
      description: '',
      model_class: 'CustomModel'
    });
  };

  const getUseCaseIcon = (usecase: UseCase) => {
    if (usecase.is_default) {
      return <Shield className="w-5 h-5 text-blue-600" />;
    }
    return <Crown className="w-5 h-5 text-purple-600" />;
  };

  const getUseCaseBadge = (usecase: UseCase) => {
    if (usecase.is_default) {
      return <Badge variant="secondary" className="bg-blue-100 text-blue-800">Default</Badge>;
    }
    return <Badge variant="secondary" className="bg-purple-100 text-purple-800">Custom</Badge>;
  };

  const isAssigned = (usecaseId: string) => {
    return assignments.some(assignment => 
      assignment.usecase_id === usecaseId && assignment.is_active
    );
  };

  const getAssignmentInfo = (usecaseId: string) => {
    return assignments.find(assignment => 
      assignment.usecase_id === usecaseId && assignment.is_active
    );
  };

  const customUseCases = userUseCases.filter(uc => !uc.is_default);
  const availableUseCases = userUseCases.filter(uc => uc.is_default);

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <div className="flex items-center space-x-2">
          <Zap className="w-6 h-6" />
          <h2 className="text-2xl font-bold">Use Case Management</h2>
        </div>
        <Dialog open={isCreateModalOpen} onOpenChange={setIsCreateModalOpen}>
          <DialogTrigger asChild>
            <Button onClick={() => resetForm()}>
              <Plus className="w-4 h-4 mr-2" />
              Create Custom Use Case
            </Button>
          </DialogTrigger>
          <DialogContent className="max-w-md">
            <DialogHeader>
              <DialogTitle>Create Custom Use Case</DialogTitle>
            </DialogHeader>
            <div className="space-y-4">
              <div>
                <Label htmlFor="usecase_id">Use Case ID</Label>
                <Input
                  id="usecase_id"
                  value={formData.usecase_id}
                  onChange={(e) => setFormData(prev => ({ 
                    ...prev, 
                    usecase_id: e.target.value.toLowerCase().replace(/\s+/g, '-')
                  }))}
                  placeholder="custom-detection-1"
                />
              </div>
              <div>
                <Label htmlFor="name">Name</Label>
                <Input
                  id="name"
                  value={formData.name}
                  onChange={(e) => setFormData(prev => ({ ...prev, name: e.target.value }))}
                  placeholder="Custom Detection"
                />
              </div>
              <div>
                <Label htmlFor="description">Description</Label>
                <Textarea
                  id="description"
                  value={formData.description}
                  onChange={(e) => setFormData(prev => ({ ...prev, description: e.target.value }))}
                  placeholder="Describe what this use case does..."
                  rows={3}
                />
              </div>
              <div>
                <Label htmlFor="model_class">Model Class</Label>
                <Input
                  id="model_class"
                  value={formData.model_class}
                  onChange={(e) => setFormData(prev => ({ ...prev, model_class: e.target.value }))}
                  placeholder="CustomDetectionModel"
                />
              </div>
              <div className="flex justify-end space-x-2">
                <Button variant="outline" onClick={() => setIsCreateModalOpen(false)}>
                  Cancel
                </Button>
                <Button onClick={handleCreateCustomUseCase} disabled={loading}>
                  {loading ? 'Creating...' : 'Create Use Case'}
                </Button>
              </div>
            </div>
          </DialogContent>
        </Dialog>
      </div>

      <Tabs defaultValue="available" className="w-full">
        <TabsList className="grid w-full grid-cols-3">
          <TabsTrigger value="available">Available Use Cases</TabsTrigger>
          <TabsTrigger value="custom">Custom Use Cases</TabsTrigger>
          <TabsTrigger value="assignments">My Assignments</TabsTrigger>
        </TabsList>

        <TabsContent value="available" className="space-y-4">
          <div className="grid gap-4">
            {availableUseCases.map((usecase) => (
              <Card key={usecase.usecase_id}>
                <CardContent className="p-4">
                  <div className="flex justify-between items-start">
                    <div className="space-y-2 flex-1">
                      <div className="flex items-center space-x-2">
                        {getUseCaseIcon(usecase)}
                        <h3 className="font-semibold">{usecase.name}</h3>
                        {getUseCaseBadge(usecase)}
                        {isAssigned(usecase.usecase_id) && (
                          <Badge variant="default" className="bg-green-100 text-green-800">
                            Assigned
                          </Badge>
                        )}
                      </div>
                      <p className="text-sm text-gray-600">{usecase.description}</p>
                      <div className="text-xs text-gray-500">
                        Model: {usecase.model_class}
                      </div>
                    </div>
                    <div className="flex space-x-2">
                      {!isAssigned(usecase.usecase_id) ? (
                        <Button
                          size="sm"
                          onClick={() => assignUseCaseToUser(usecase.usecase_id)}
                        >
                          Assign
                        </Button>
                      ) : (
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => revokeUseCaseAssignment(usecase.usecase_id)}
                        >
                          Revoke
                        </Button>
                      )}
                    </div>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        </TabsContent>

        <TabsContent value="custom" className="space-y-4">
          <div className="grid gap-4">
            {customUseCases.length === 0 ? (
              <Card>
                <CardContent className="p-8 text-center">
                  <Crown className="w-12 h-12 mx-auto text-gray-400 mb-4" />
                  <h3 className="text-lg font-semibold text-gray-600 mb-2">
                    No Custom Use Cases
                  </h3>
                  <p className="text-gray-500 mb-4">
                    Create custom use cases for specialized detection needs
                  </p>
                  <Button onClick={() => setIsCreateModalOpen(true)}>
                    <Plus className="w-4 h-4 mr-2" />
                    Create First Custom Use Case
                  </Button>
                </CardContent>
              </Card>
            ) : (
              customUseCases.map((usecase) => (
                <Card key={usecase.usecase_id}>
                  <CardContent className="p-4">
                    <div className="flex justify-between items-start">
                      <div className="space-y-2 flex-1">
                        <div className="flex items-center space-x-2">
                          {getUseCaseIcon(usecase)}
                          <h3 className="font-semibold">{usecase.name}</h3>
                          {getUseCaseBadge(usecase)}
                        </div>
                        <p className="text-sm text-gray-600">{usecase.description}</p>
                        <div className="text-xs text-gray-500">
                          Model: {usecase.model_class} | Created: {new Date(usecase.created_at).toLocaleDateString()}
                        </div>
                      </div>
                      <div className="flex space-x-2">
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => revokeUseCaseAssignment(usecase.usecase_id)}
                        >
                          Remove
                        </Button>
                      </div>
                    </div>
                  </CardContent>
                </Card>
              ))
            )}
          </div>
        </TabsContent>

        <TabsContent value="assignments" className="space-y-4">
          <div className="grid gap-4">
            {assignments.filter(a => a.is_active).map((assignment) => {
              const usecase = userUseCases.find(uc => uc.usecase_id === assignment.usecase_id);
              if (!usecase) return null;

              return (
                <Card key={assignment._id}>
                  <CardContent className="p-4">
                    <div className="flex justify-between items-start">
                      <div className="space-y-2 flex-1">
                        <div className="flex items-center space-x-2">
                          {getUseCaseIcon(usecase)}
                          <h3 className="font-semibold">{usecase.name}</h3>
                          {getUseCaseBadge(usecase)}
                          {assignment.assigned_by_crm && (
                            <Badge variant="secondary" className="bg-orange-100 text-orange-800">
                              CRM Assigned
                            </Badge>
                          )}
                        </div>
                        <p className="text-sm text-gray-600">{usecase.description}</p>
                        <div className="text-xs text-gray-500">
                          Assigned: {new Date(assignment.assigned_at).toLocaleDateString()}
                          {assignment.assigned_by_crm && ' (via CRM)'}
                        </div>
                      </div>
                      <div className="flex space-x-2">
                        {!assignment.assigned_by_crm && (
                          <Button
                            variant="outline"
                            size="sm"
                            onClick={() => revokeUseCaseAssignment(usecase.usecase_id)}
                          >
                            Revoke
                          </Button>
                        )}
                      </div>
                    </div>
                  </CardContent>
                </Card>
              );
            })}
          </div>
        </TabsContent>
      </Tabs>
    </div>
  );
};

export default UseCaseManagement;