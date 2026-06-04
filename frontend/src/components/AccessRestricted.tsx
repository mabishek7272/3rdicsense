import { useState } from 'react';
import { Card, CardContent } from './ui/card';
import { Button } from './ui/button';
import { Badge } from './ui/badge';
import { Textarea } from './ui/textarea';
import { Label } from './ui/label';
import { Checkbox } from './ui/checkbox';
import {
  Shield,
  Lock,
  UserX,
  Mail,
  Phone,
  Building,
  AlertTriangle,
  Send,
  Eye,
  Camera,
  Bell,
  Plus,
  Settings,
  CheckCircle
} from 'lucide-react';

interface AccessRestrictedProps {
  restrictedFeature: 'cameras' | 'alerts' | 'management';
  parentAccount?: string;
  currentUser?: {
    username: string;
    profile: {
      name: string;
    };
  };
}

interface RequestedPermissions {
  cameras: {
    canView: boolean;
    canAdd: boolean;
    canModify: boolean;
    canDelete: boolean;
  };
  alerts: {
    canViewLive: boolean;
    canViewHistory: boolean;
    receivePushNotifications: boolean;
  };
}

export function AccessRestricted({ 
  restrictedFeature,
  parentAccount = "admin-SVS-groups@svs.in",
  currentUser
}: AccessRestrictedProps) {
  const [showRequestModal, setShowRequestModal] = useState(false);
  const [requestMessage, setRequestMessage] = useState('');
  const [requestedPermissions, setRequestedPermissions] = useState<RequestedPermissions>({
    cameras: {
      canView: false,
      canAdd: false,
      canModify: false,
      canDelete: false
    },
    alerts: {
      canViewLive: false,
      canViewHistory: false,
      receivePushNotifications: false
    }
  });
  const [requestSubmitted, setRequestSubmitted] = useState(false);
  const [loading, setLoading] = useState(false);

  const getFeatureInfo = () => {
    switch (restrictedFeature) {
      case 'cameras':
        return {
          title: 'Camera Access Restricted',
          description: 'You need camera access permissions to view and manage cameras.',
          icon: <Camera className="h-12 w-12" />,
          permissions: [
            { key: 'canView', label: 'View camera feeds and status', icon: <Eye className="h-4 w-4" /> },
            { key: 'canAdd', label: 'Add new cameras to the system', icon: <Plus className="h-4 w-4" /> },
            { key: 'canModify', label: 'Modify camera settings and configuration', icon: <Settings className="h-4 w-4" /> },
            { key: 'canDelete', label: 'Remove cameras from the system', icon: <UserX className="h-4 w-4" /> }
          ]
        };
      case 'alerts':
        return {
          title: 'Alert Access Restricted',
          description: 'You need alert access permissions to view and manage security alerts.',
          icon: <Bell className="h-12 w-12" />,
          permissions: [
            { key: 'canViewLive', label: 'Receive live alert notifications', icon: <Bell className="h-4 w-4" /> },
            { key: 'canViewHistory', label: 'View historical alert data', icon: <Eye className="h-4 w-4" /> },
            { key: 'receivePushNotifications', label: 'Get push notifications for alerts', icon: <AlertTriangle className="h-4 w-4" /> }
          ]
        };
      case 'management':
        return {
          title: 'Management Access Restricted',
          description: 'Management features are only available to parent account holders.',
          icon: <Shield className="h-12 w-12" />,
          permissions: []
        };
      default:
        return {
          title: 'Access Restricted',
          description: 'You do not have permission to access this feature.',
          icon: <Lock className="h-12 w-12" />,
          permissions: []
        };
    }
  };

  const handleSubmitRequest = async () => {
    try {
      setLoading(true);
      const token = localStorage.getItem('csense_auth_token');
      
      const requestData = {
        request_type: `${restrictedFeature}_access`,
        requested_permissions: restrictedFeature === 'cameras' 
          ? { cameras: requestedPermissions.cameras }
          : { alerts: requestedPermissions.alerts },
        message: requestMessage
      };

      const response = await fetch('/api/management/access-requests', {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify(requestData)
      });

      if (response.ok) {
        setRequestSubmitted(true);
        setShowRequestModal(false);
      } else {
        const error = await response.json();
        alert(`Failed to submit request: ${error.detail || 'Unknown error'}`);
      }
    } catch (error) {
      console.error('Failed to submit access request:', error);
      alert('Failed to submit request. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const handleContactAdmin = () => {
    const subject = encodeURIComponent(`Access Request - ${restrictedFeature.toUpperCase()} Access`);
    const body = encodeURIComponent(
      `Hello,\n\nI am requesting access to ${restrictedFeature} features in the C.SENSE system.\n\n` +
      `My account: ${currentUser?.username || 'Unknown'}\n` +
      `Name: ${currentUser?.profile?.name || 'Unknown'}\n\n` +
      `Please grant me the necessary permissions.\n\nThank you.`
    );
    
    window.open(`mailto:${parentAccount}?subject=${subject}&body=${body}`);
  };

  const featureInfo = getFeatureInfo();

  if (requestSubmitted) {
    return (
      <div className="p-6 min-h-screen flex items-center justify-center relative">
        <Card className="bg-white/5 border-white/10 backdrop-blur-xl max-w-md w-full relative z-10 shadow-2xl">
          <CardContent className="p-8 text-center">
            <div className="flex justify-center mb-4">
              <div className="p-3 bg-green-500/20 rounded-xl shadow-[0_0_15px_rgba(34,197,94,0.15)]">
                <CheckCircle className="h-12 w-12 text-green-400 drop-shadow-[0_0_8px_currentColor]" />
              </div>
            </div>
            <h2 className="text-xl font-bold text-white mb-2 tracking-tight">
              Request Submitted
            </h2>
            <p className="text-blue-100/70 font-light mb-6">
              Your access request has been sent to the administrator. You will be notified once it's reviewed.
            </p>
            <Button
              onClick={() => window.location.reload()}
              className="bg-blue-600 hover:bg-blue-500 text-white shadow-[0_0_15px_rgba(37,99,235,0.4)]"
            >
              Return to Dashboard
            </Button>
          </CardContent>
        </Card>
      </div>
    );
  }

  return (
    <div className="p-6 min-h-screen flex items-center justify-center relative">
      {/* Fallback pattern background if used outside the enterprise-shell */}
      <div className="absolute inset-0 bg-[#0a0b14] z-0 -z-10" style={{ backgroundImage: 'radial-gradient(rgba(255, 255, 255, 0.03) 1px, transparent 1px)', backgroundSize: '24px 24px' }} />

      <Card className="bg-white/5 border-white/10 backdrop-blur-xl max-w-2xl w-full relative z-10 shadow-2xl">
        <CardContent className="p-8">
          {/* Header */}
          <div className="text-center mb-8">
            <div className="flex justify-center mb-4">
              <div className="p-4 rounded-xl bg-red-500/10 shadow-[0_0_15px_rgba(239,68,68,0.15)] inline-block">
                <div className="text-red-400 drop-shadow-[0_0_8px_currentColor]">
                  {featureInfo.icon}
                </div>
              </div>
            </div>
            <h1 className="text-2xl font-bold text-white mb-2 tracking-tight">
              {featureInfo.title}
            </h1>
            <p className="text-blue-100/70 font-light">
              {featureInfo.description}
            </p>
          </div>

          {/* Account Info */}
          <div className="p-4 rounded-xl bg-white/5 border border-white/10 mb-6 backdrop-blur-md">
            <div className="flex items-center gap-3 mb-3">
              <UserX className="h-5 w-5 text-orange-400 drop-shadow-[0_0_8px_currentColor]" />
              <span className="font-bold text-white tracking-wide">
                Sub-user Account
              </span>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-sm">
              <div className="text-blue-100">
                <span className="text-blue-200/50 font-medium">Account:</span> {currentUser?.username || 'Unknown'}
              </div>
              <div className="text-blue-100">
                <span className="text-blue-200/50 font-medium">Name:</span> {currentUser?.profile?.name || 'Unknown'}
              </div>
              <div className="text-blue-100 md:col-span-2">
                <span className="text-blue-200/50 font-medium">Parent Account:</span> {parentAccount}
              </div>
            </div>
          </div>

          {/* Action Message */}
          <div className="text-center mb-8 p-4 rounded-xl bg-blue-500/10 border border-blue-500/20 backdrop-blur-md">
            <p className="text-blue-300 font-medium tracking-tight mb-2 text-sm leading-relaxed">
              To access {restrictedFeature} features, please contact your main administrator or request access below.
            </p>
          </div>

          {/* Action Buttons */}
          <div className="flex flex-col sm:flex-row gap-4 justify-center mb-8">
            <Button
              onClick={() => setShowRequestModal(true)}
              className="bg-blue-600 hover:bg-blue-500 text-white shadow-[0_0_15px_rgba(37,99,235,0.4)] transition-all"
              disabled={restrictedFeature === 'management'}
            >
              <Send className="h-4 w-4 mr-2" />
              Request Access
            </Button>
            <Button
              onClick={handleContactAdmin}
              variant="outline"
              className="border-white/10 text-blue-300 hover:bg-white/10 hover:text-white transition-all bg-transparent"
            >
              <Mail className="h-4 w-4 mr-2" />
              Contact Admin
            </Button>
          </div>

          {/* Management Note */}
          {restrictedFeature === 'management' && (
            <div className="text-center p-4 rounded-xl bg-yellow-500/10 border border-yellow-500/20 backdrop-blur-md">
              <AlertTriangle className="h-5 w-5 text-yellow-400 mx-auto mb-3 drop-shadow-[0_0_8px_currentColor]" />
              <p className="text-sm text-yellow-200/80 font-light leading-relaxed">
                Management features are exclusively available to parent account holders and cannot be requested by sub-users.
              </p>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Request Access Modal */}
      {showRequestModal && restrictedFeature !== 'management' && (
        <div className="fixed inset-0 bg-[#0a0b14]/80 backdrop-blur-md flex items-center justify-center z-50 p-4">
          <div className="bg-[#12121A]/80 backdrop-blur-2xl border border-white/10 rounded-2xl p-8 w-full max-w-lg max-h-[90vh] overflow-y-auto shadow-2xl relative">
            <div className="absolute top-0 right-0 w-full h-1 bg-gradient-to-r from-blue-600 via-purple-600 to-emerald-500 rounded-t-2xl"></div>
            <h2 className="text-xl font-bold text-white mb-6 flex items-center gap-2 tracking-tight">
              <Shield className="h-5 w-5 text-blue-400 drop-shadow-[0_0_8px_currentColor]" />
              Request {restrictedFeature.charAt(0).toUpperCase() + restrictedFeature.slice(1)} Access
            </h2>

            {/* Permission Selection */}
            <div className="space-y-5 mb-8">
              <h3 className="font-medium text-blue-100 border-b border-white/10 pb-2">
                Select required permissions:
              </h3>
              
              {featureInfo.permissions.map((permission) => (
                <div key={permission.key} className="flex items-start space-x-3 p-3 rounded-lg hover:bg-white/5 transition-colors group">
                  <Checkbox
                    id={permission.key}
                    checked={restrictedFeature === 'cameras' 
                      ? requestedPermissions.cameras[permission.key as keyof typeof requestedPermissions.cameras]
                      : requestedPermissions.alerts[permission.key as keyof typeof requestedPermissions.alerts]
                    }
                    onCheckedChange={(checked) => {
                      if (restrictedFeature === 'cameras') {
                        setRequestedPermissions({
                          ...requestedPermissions,
                          cameras: {
                            ...requestedPermissions.cameras,
                            [permission.key]: !!checked
                          }
                        });
                      } else {
                        setRequestedPermissions({
                          ...requestedPermissions,
                          alerts: {
                            ...requestedPermissions.alerts,
                            [permission.key]: !!checked
                          }
                        });
                      }
                    }}
                    className="border-white/20 data-[state=checked]:bg-blue-600 data-[state=checked]:border-blue-600 mt-1"
                  />
                  <div className="flex-1">
                    <Label 
                      htmlFor={permission.key} 
                      className="flex items-center gap-2 text-gray-300 group-hover:text-white cursor-pointer transition-colors"
                    >
                      <span className="text-blue-400 group-hover:text-blue-300">
                        {permission.icon}
                      </span>
                      {permission.label}
                    </Label>
                  </div>
                </div>
              ))}
            </div>

            {/* Message */}
            <div className="mb-8">
              <Label className="text-blue-100 font-medium mb-2 block">
                Message (Optional)
              </Label>
              <Textarea
                value={requestMessage}
                onChange={(e) => setRequestMessage(e.target.value)}
                placeholder="Explain why you need this access..."
                className="bg-white/5 border-white/10 text-white placeholder:text-gray-500 focus:border-blue-500/50 min-h-[100px]"
                rows={3}
              />
            </div>

            {/* Buttons */}
            <div className="flex justify-end gap-3 pt-4 border-t border-white/10">
              <Button
                variant="ghost"
                onClick={() => setShowRequestModal(false)}
                disabled={loading}
                className="text-gray-400 hover:text-white hover:bg-white/10"
              >
                Cancel
              </Button>
              <Button
                onClick={handleSubmitRequest}
                disabled={loading || (
                  restrictedFeature === 'cameras' 
                    ? !Object.values(requestedPermissions.cameras).some(Boolean)
                    : !Object.values(requestedPermissions.alerts).some(Boolean)
                )}
                className="bg-blue-600 hover:bg-blue-500 text-white shadow-[0_0_15px_rgba(37,99,235,0.4)] disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {loading ? (
                  <>
                    <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white mr-2"></div>
                    Submitting...
                  </>
                ) : (
                  <>
                    <Send className="h-4 w-4 mr-2" />
                    Submit Request
                  </>
                )}
              </Button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}