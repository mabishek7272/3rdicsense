import React, { useState, useEffect } from 'react';

// Simple replacements for missing UI components
const Card = ({ children, className = '', onClick, ...props }: { children: React.ReactNode; className?: string; onClick?: () => void; [key: string]: any }) => (
  <div className={`bg-white shadow rounded-lg ${className}`} onClick={onClick} {...props}>{children}</div>
);
const CardHeader = ({ children }: { children: React.ReactNode }) => (
  <div className="px-6 py-4 border-b border-gray-200">{children}</div>
);
const CardTitle = ({ children, className = '' }: { children: React.ReactNode; className?: string }) => (
  <h3 className={`text-lg font-medium text-gray-900 ${className}`}>{children}</h3>
);
const CardContent = ({ children, className = '' }: { children: React.ReactNode; className?: string }) => (
  <div className={`px-6 py-4 ${className}`}>{children}</div>
);
const Button = ({ children, onClick, className = '', variant = 'default', size = 'default', ...props }: any) => (
  <button onClick={onClick} className={`px-4 py-2 rounded-md font-medium ${variant === 'outline' ? 'border border-gray-300 bg-white text-gray-700 hover:bg-gray-50' : 'bg-blue-600 text-white hover:bg-blue-700'} ${className}`} {...props}>{children}</button>
);
const Input = ({ className = '', ...props }: any) => (
  <input className={`block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500 sm:text-sm ${className}`} {...props} />
);
const Textarea = ({ className = '', ...props }: any) => (
  <textarea className={`block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500 sm:text-sm ${className}`} {...props} />
);
const Badge = ({ children, className = '', variant = 'default' }: any) => (
  <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${variant === 'outline' ? 'border border-gray-300 text-gray-700' : 'bg-gray-100 text-gray-800'} ${className}`}>{children}</span>
);

// Simple icon replacements
const MessageSquare = ({ className }: { className?: string }) => <span className={className}>💬</span>;
const Phone = ({ className }: { className?: string }) => <span className={className}>📞</span>;
const Mail = ({ className }: { className?: string }) => <span className={className}>📧</span>;
const Video = ({ className }: { className?: string }) => <span className={className}>📹</span>;
const Plus = ({ className }: { className?: string }) => <span className={className}>➕</span>;
const Search = ({ className }: { className?: string }) => <span className={className}>🔍</span>;
const Calendar = ({ className }: { className?: string }) => <span className={className}>📅</span>;
const User = ({ className }: { className?: string }) => <span className={className}>👤</span>;
const Clock = ({ className }: { className?: string }) => <span className={className}>🕐</span>;
const Tag = ({ className }: { className?: string }) => <span className={className}>🏷️</span>;
const FileText = ({ className }: { className?: string }) => <span className={className}>📄</span>;
const Download = ({ className }: { className?: string }) => <span className={className}>⬇️</span>;

interface ConversationLog {
  id: string;
  customerId: string;
  customerName: string;
  customerEmail: string;
  type: 'call' | 'email' | 'chat' | 'video' | 'meeting';
  subject: string;
  content: string;
  status: 'open' | 'in-progress' | 'resolved' | 'closed';
  priority: 'low' | 'medium' | 'high' | 'urgent';
  tags: string[];
  createdAt: string;
  updatedAt: string;
  createdBy: string;
  assignedTo?: string;
  duration?: number; // in minutes
  attachments?: string[];
  followUpDate?: string;
  resolution?: string;
}

interface CustomerConversationLogsProps {
  customerId?: string;
  onAddLog: (log: Omit<ConversationLog, 'id' | 'createdAt' | 'updatedAt'>) => void;
  onUpdateLog: (logId: string, updates: Partial<ConversationLog>) => void;
}

export function CustomerConversationLogs({ customerId, onAddLog, onUpdateLog }: CustomerConversationLogsProps) {
  const [logs, setLogs] = useState<ConversationLog[]>([]);
  const [searchTerm, setSearchTerm] = useState('');
  const [selectedType, setSelectedType] = useState<string>('all');
  const [selectedStatus, setSelectedStatus] = useState<string>('all');
  const [showAddLog, setShowAddLog] = useState(false);
  const [selectedLog, setSelectedLog] = useState<ConversationLog | null>(null);

  // Mock data - replace with actual API calls
  useEffect(() => {
    const mockLogs: ConversationLog[] = [
      {
        id: '1',
        customerId: 'cust1',
        customerName: 'John Smith',
        customerEmail: 'john@company.com',
        type: 'call',
        subject: 'Camera installation support',
        content: 'Customer called regarding issues with camera installation. Provided step-by-step guidance for network configuration.',
        status: 'resolved',
        priority: 'medium',
        tags: ['installation', 'network', 'support'],
        createdAt: '2024-01-15T10:30:00Z',
        updatedAt: '2024-01-15T11:00:00Z',
        createdBy: 'support@csense.com',
        assignedTo: 'tech1@csense.com',
        duration: 30,
        resolution: 'Guided customer through network configuration. Issue resolved.'
      },
      {
        id: '2',
        customerId: 'cust1',
        customerName: 'John Smith',
        customerEmail: 'john@company.com',
        type: 'email',
        subject: 'Follow-up on installation',
        content: 'Sent follow-up email with additional documentation and configuration files.',
        status: 'closed',
        priority: 'low',
        tags: ['follow-up', 'documentation'],
        createdAt: '2024-01-16T09:15:00Z',
        updatedAt: '2024-01-16T09:15:00Z',
        createdBy: 'tech1@csense.com',
        attachments: ['config.json', 'setup_guide.pdf']
      },
      {
        id: '3',
        customerId: 'cust2',
        customerName: 'Sarah Johnson',
        customerEmail: 'sarah@warehouse.com',
        type: 'chat',
        subject: 'Alert configuration help',
        content: 'Customer needs help configuring motion detection alerts for warehouse cameras.',
        status: 'in-progress',
        priority: 'high',
        tags: ['alerts', 'configuration', 'motion-detection'],
        createdAt: '2024-01-15T14:20:00Z',
        updatedAt: '2024-01-15T15:45:00Z',
        createdBy: 'sarah@warehouse.com',
        assignedTo: 'support@csense.com',
        followUpDate: '2024-01-17T10:00:00Z'
      }
    ];

    // Filter by customer if specified
    const filteredLogs = customerId 
      ? mockLogs.filter(log => log.customerId === customerId)
      : mockLogs;

    setLogs(filteredLogs);
  }, [customerId]);

  const filteredLogs = logs.filter(log => {
    const matchesSearch = log.subject.toLowerCase().includes(searchTerm.toLowerCase()) ||
                         log.content.toLowerCase().includes(searchTerm.toLowerCase()) ||
                         log.customerName.toLowerCase().includes(searchTerm.toLowerCase()) ||
                         log.tags.some(tag => tag.toLowerCase().includes(searchTerm.toLowerCase()));
    const matchesType = selectedType === 'all' || log.type === selectedType;
    const matchesStatus = selectedStatus === 'all' || log.status === selectedStatus;
    return matchesSearch && matchesType && matchesStatus;
  });

  const getTypeIcon = (type: string) => {
    switch (type) {
      case 'call': return <Phone className="w-4 h-4" />;
      case 'email': return <Mail className="w-4 h-4" />;
      case 'video': return <Video className="w-4 h-4" />;
      case 'chat': return <MessageSquare className="w-4 h-4" />;
      default: return <MessageSquare className="w-4 h-4" />;
    }
  };

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'open': return 'bg-blue-100 text-blue-800';
      case 'in-progress': return 'bg-yellow-100 text-yellow-800';
      case 'resolved': return 'bg-green-100 text-green-800';
      case 'closed': return 'bg-gray-100 text-gray-800';
      default: return 'bg-gray-100 text-gray-800';
    }
  };

  const getPriorityColor = (priority: string) => {
    switch (priority) {
      case 'urgent': return 'bg-red-100 text-red-800';
      case 'high': return 'bg-orange-100 text-orange-800';
      case 'medium': return 'bg-yellow-100 text-yellow-800';
      case 'low': return 'bg-green-100 text-green-800';
      default: return 'bg-gray-100 text-gray-800';
    }
  };

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  const AddLogForm = ({ onSubmit, onCancel }: any) => {
    const [formData, setFormData] = useState({
      customerId: customerId || '',
      customerName: '',
      customerEmail: '',
      type: 'call' as ConversationLog['type'],
      subject: '',
      content: '',
      status: 'open' as ConversationLog['status'],
      priority: 'medium' as ConversationLog['priority'],
      tags: '',
      createdBy: 'current-user@csense.com',
      duration: 0,
      followUpDate: ''
    });

    return (
      <Card className="mb-6">
        <CardHeader>
          <CardTitle>Add New Conversation Log</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium mb-1">Customer Name</label>
              <Input
                value={formData.customerName}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) => setFormData({...formData, customerName: e.target.value})}
                placeholder="Customer name"
              />
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">Customer Email</label>
              <Input
                value={formData.customerEmail}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) => setFormData({...formData, customerEmail: e.target.value})}
                placeholder="customer@company.com"
              />
            </div>
          </div>

          <div className="grid grid-cols-3 gap-4">
            <div>
              <label className="block text-sm font-medium mb-1">Type</label>
              <select
                value={formData.type}
                onChange={(e) => setFormData({...formData, type: e.target.value as ConversationLog['type']})}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
              >
                <option value="call">Phone Call</option>
                <option value="email">Email</option>
                <option value="chat">Chat</option>
                <option value="video">Video Call</option>
                <option value="meeting">Meeting</option>
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">Status</label>
              <select
                value={formData.status}
                onChange={(e) => setFormData({...formData, status: e.target.value as ConversationLog['status']})}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
              >
                <option value="open">Open</option>
                <option value="in-progress">In Progress</option>
                <option value="resolved">Resolved</option>
                <option value="closed">Closed</option>
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">Priority</label>
              <select
                value={formData.priority}
                onChange={(e) => setFormData({...formData, priority: e.target.value as ConversationLog['priority']})}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
              >
                <option value="low">Low</option>
                <option value="medium">Medium</option>
                <option value="high">High</option>
                <option value="urgent">Urgent</option>
              </select>
            </div>
          </div>

          <div>
            <label className="block text-sm font-medium mb-1">Subject</label>
            <Input
              value={formData.subject}
              onChange={(e: React.ChangeEvent<HTMLInputElement>) => setFormData({...formData, subject: e.target.value})}
              placeholder="Conversation subject"
            />
          </div>

          <div>
            <label className="block text-sm font-medium mb-1">Content</label>
            <Textarea
              value={formData.content}
              onChange={(e: React.ChangeEvent<HTMLTextAreaElement>) => setFormData({...formData, content: e.target.value})}
              placeholder="Detailed conversation notes..."
              rows={4}
            />
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium mb-1">Tags (comma-separated)</label>
              <Input
                value={formData.tags}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) => setFormData({...formData, tags: e.target.value})}
                placeholder="support, installation, configuration"
              />
            </div>
            <div>
              <label className="block text-sm font-medium mb-1">Duration (minutes)</label>
              <Input
                type="number"
                value={formData.duration}
                onChange={(e: React.ChangeEvent<HTMLInputElement>) => setFormData({...formData, duration: parseInt(e.target.value) || 0})}
                placeholder="0"
              />
            </div>
          </div>

          <div className="flex gap-2">
            <Button 
              onClick={() => {
                const logData = {
                  ...formData,
                  tags: formData.tags.split(',').map(tag => tag.trim()).filter(tag => tag)
                };
                onSubmit(logData);
              }}
              className="bg-blue-600 hover:bg-blue-700"
            >
              Add Log
            </Button>
            <Button variant="outline" onClick={onCancel}>
              Cancel
            </Button>
          </div>
        </CardContent>
      </Card>
    );
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex justify-between items-center">
        <div>
          <h2 className="text-2xl font-bold text-gray-900">Customer Conversations</h2>
          <p className="text-gray-600">Track all customer interactions and support requests</p>
        </div>
        <Button 
          onClick={() => setShowAddLog(true)}
          className="bg-blue-600 hover:bg-blue-700"
        >
          <Plus className="w-4 h-4 mr-2" />
          Add Log
        </Button>
      </div>

      {/* Filters */}
      <Card>
        <CardContent className="pt-6">
          <div className="flex gap-4">
            <div className="flex-1">
              <div className="relative">
                <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400 w-4 h-4" />
                <Input
                  placeholder="Search conversations..."
                  value={searchTerm}
                  onChange={(e: React.ChangeEvent<HTMLInputElement>) => setSearchTerm(e.target.value)}
                  className="pl-10"
                />
              </div>
            </div>
            <select
              value={selectedType}
              onChange={(e) => setSelectedType(e.target.value)}
              className="px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              <option value="all">All Types</option>
              <option value="call">Phone Calls</option>
              <option value="email">Emails</option>
              <option value="chat">Chats</option>
              <option value="video">Video Calls</option>
              <option value="meeting">Meetings</option>
            </select>
            <select
              value={selectedStatus}
              onChange={(e) => setSelectedStatus(e.target.value)}
              className="px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              <option value="all">All Status</option>
              <option value="open">Open</option>
              <option value="in-progress">In Progress</option>
              <option value="resolved">Resolved</option>
              <option value="closed">Closed</option>
            </select>
          </div>
        </CardContent>
      </Card>

      {/* Add Log Form */}
      {showAddLog && (
        <AddLogForm
          onSubmit={(data: any) => {
            onAddLog(data);
            setShowAddLog(false);
          }}
          onCancel={() => setShowAddLog(false)}
        />
      )}

      {/* Conversation Logs */}
      <div className="space-y-4">
        {filteredLogs.map((log) => (
          <Card key={log.id} className="hover:shadow-lg transition-shadow cursor-pointer"
                onClick={() => setSelectedLog(log)}>
            <CardContent className="pt-6">
              <div className="flex justify-between items-start mb-4">
                <div className="flex items-center gap-3">
                  <div className="p-2 bg-gray-100 rounded-lg">
                    {getTypeIcon(log.type)}
                  </div>
                  <div>
                    <h3 className="font-semibold text-lg">{log.subject}</h3>
                    <div className="flex items-center gap-2 text-sm text-gray-600">
                      <User className="w-4 h-4" />
                      <span>{log.customerName}</span>
                      <span>•</span>
                      <span>{log.customerEmail}</span>
                    </div>
                  </div>
                </div>
                <div className="flex items-center gap-2">
                  <Badge className={getPriorityColor(log.priority)}>
                    {log.priority}
                  </Badge>
                  <Badge className={getStatusColor(log.status)}>
                    {log.status}
                  </Badge>
                </div>
              </div>

              <p className="text-gray-700 mb-4 line-clamp-2">{log.content}</p>

              <div className="flex items-center justify-between">
                <div className="flex items-center gap-4 text-sm text-gray-500">
                  <div className="flex items-center gap-1">
                    <Calendar className="w-4 h-4" />
                    <span>{formatDate(log.createdAt)}</span>
                  </div>
                  {log.duration && (
                    <div className="flex items-center gap-1">
                      <Clock className="w-4 h-4" />
                      <span>{log.duration} min</span>
                    </div>
                  )}
                  {log.assignedTo && (
                    <div className="flex items-center gap-1">
                      <User className="w-4 h-4" />
                      <span>{log.assignedTo}</span>
                    </div>
                  )}
                </div>

                <div className="flex items-center gap-2">
                  {log.tags.map((tag) => (
                    <Badge key={tag} variant="outline" className="text-xs">
                      <Tag className="w-3 h-3 mr-1" />
                      {tag}
                    </Badge>
                  ))}
                </div>
              </div>

              {log.attachments && log.attachments.length > 0 && (
                <div className="mt-3 pt-3 border-t">
                  <div className="flex items-center gap-2 text-sm text-gray-600">
                    <FileText className="w-4 h-4" />
                    <span>{log.attachments.length} attachment(s)</span>
                    <Button variant="outline" size="sm">
                      <Download className="w-3 h-3 mr-1" />
                      Download
                    </Button>
                  </div>
                </div>
              )}
            </CardContent>
          </Card>
        ))}
      </div>

      {/* Empty State */}
      {filteredLogs.length === 0 && (
        <Card>
          <CardContent className="text-center py-12">
            <MessageSquare className="w-12 h-12 text-gray-400 mx-auto mb-4" />
            <h3 className="text-lg font-medium text-gray-900 mb-2">No conversation logs found</h3>
            <p className="text-gray-600 mb-4">
              {searchTerm || selectedType !== 'all' || selectedStatus !== 'all'
                ? 'Try adjusting your filters'
                : 'Start tracking customer conversations'}
            </p>
            {!searchTerm && selectedType === 'all' && selectedStatus === 'all' && (
              <Button onClick={() => setShowAddLog(true)} className="bg-blue-600 hover:bg-blue-700">
                <Plus className="w-4 h-4 mr-2" />
                Add First Log
              </Button>
            )}
          </CardContent>
        </Card>
      )}

      {/* Log Detail Modal */}
      {selectedLog && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
          <Card className="w-full max-w-2xl max-h-[90vh] overflow-auto">
            <CardHeader>
              <div className="flex justify-between items-start">
                <div>
                  <CardTitle className="flex items-center gap-2">
                    {getTypeIcon(selectedLog.type)}
                    {selectedLog.subject}
                  </CardTitle>
                  <p className="text-gray-600">{selectedLog.customerName} • {selectedLog.customerEmail}</p>
                </div>
                <Button variant="outline" onClick={() => setSelectedLog(null)}>
                  ✕
                </Button>
              </div>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex gap-2">
                <Badge className={getStatusColor(selectedLog.status)}>
                  {selectedLog.status}
                </Badge>
                <Badge className={getPriorityColor(selectedLog.priority)}>
                  {selectedLog.priority}
                </Badge>
              </div>

              <div>
                <h4 className="font-medium mb-2">Content</h4>
                <p className="text-gray-700 whitespace-pre-wrap">{selectedLog.content}</p>
              </div>

              {selectedLog.resolution && (
                <div>
                  <h4 className="font-medium mb-2">Resolution</h4>
                  <p className="text-gray-700">{selectedLog.resolution}</p>
                </div>
              )}

              <div className="grid grid-cols-2 gap-4 text-sm">
                <div>
                  <span className="font-medium">Created:</span> {formatDate(selectedLog.createdAt)}
                </div>
                <div>
                  <span className="font-medium">Updated:</span> {formatDate(selectedLog.updatedAt)}
                </div>
                <div>
                  <span className="font-medium">Created by:</span> {selectedLog.createdBy}
                </div>
                {selectedLog.assignedTo && (
                  <div>
                    <span className="font-medium">Assigned to:</span> {selectedLog.assignedTo}
                  </div>
                )}
              </div>

              {selectedLog.tags.length > 0 && (
                <div>
                  <h4 className="font-medium mb-2">Tags</h4>
                  <div className="flex flex-wrap gap-2">
                    {selectedLog.tags.map((tag) => (
                      <Badge key={tag} variant="outline">
                        {tag}
                      </Badge>
                    ))}
                  </div>
                </div>
              )}
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  );
}

export default CustomerConversationLogs;