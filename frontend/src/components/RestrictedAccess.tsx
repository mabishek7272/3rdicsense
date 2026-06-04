import { Shield, Lock, Mail, Phone } from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle } from './ui/card';
import { Button } from './ui/button';

interface RestrictedAccessProps {
  darkMode?: boolean;
  feature: string;
  message?: string;
}

export function RestrictedAccess({ darkMode = false, feature, message }: RestrictedAccessProps) {
  const getFeatureInfo = (feature: string) => {
    switch (feature) {
      case 'cameras':
        return {
          title: 'Camera Access Restricted',
          description: 'You need camera viewing permissions to access this feature.',
          icon: Shield
        };
      case 'alerts':
        return {
          title: 'Alert Access Restricted', 
          description: 'You need alert viewing permissions to access this feature.',
          icon: Lock
        };
      default:
        return {
          title: 'Access Restricted',
          description: 'You don\'t have permission to access this feature.',
          icon: Lock
        };
    }
  };

  const featureInfo = getFeatureInfo(feature);
  const IconComponent = featureInfo.icon;

  return (
    <div className={`p-4 md:p-6 space-y-6 ${darkMode ? 'bg-gray-950' : 'bg-white'} min-h-screen`}>
      <Card className={`${darkMode ? 'bg-gray-900 border-gray-800' : 'bg-white border-gray-200'} max-w-md mx-auto mt-20`}>
        <CardHeader className="text-center">
          <div className="flex justify-center mb-4">
            <div className={`p-4 rounded-full ${darkMode ? 'bg-red-900/20' : 'bg-red-100'}`}>
              <IconComponent className={`h-12 w-12 ${darkMode ? 'text-red-400' : 'text-red-600'}`} />
            </div>
          </div>
          <CardTitle className={`${darkMode ? 'text-white' : 'text-gray-900'} text-xl`}>
            {featureInfo.title}
          </CardTitle>
        </CardHeader>
        <CardContent className="text-center space-y-4">
          <p className={`${darkMode ? 'text-gray-400' : 'text-gray-600'}`}>
            {message || featureInfo.description}
          </p>
          
          <div className={`p-4 rounded-lg ${darkMode ? 'bg-gray-800' : 'bg-gray-50'} text-left`}>
            <h4 className={`font-medium ${darkMode ? 'text-white' : 'text-gray-900'} mb-2`}>
              To get access:
            </h4>
            <ul className={`text-sm ${darkMode ? 'text-gray-400' : 'text-gray-600'} space-y-1`}>
              <li>• Contact your administrator</li>
              <li>• Request the necessary permissions</li>
              <li>• Wait for approval</li>
            </ul>
          </div>

          <div className="flex flex-col sm:flex-row gap-2 justify-center">
            <Button
              variant="outline"
              className={`${darkMode ? 'border-gray-700 text-gray-400 hover:text-white hover:bg-gray-800' : 'border-gray-300 text-gray-600 hover:text-gray-900 hover:bg-gray-100'}`}
            >
              <Mail className="h-4 w-4 mr-2" />
              Contact Admin
            </Button>
            <Button
              variant="outline"
              className={`${darkMode ? 'border-gray-700 text-gray-400 hover:text-white hover:bg-gray-800' : 'border-gray-300 text-gray-600 hover:text-gray-900 hover:bg-gray-100'}`}
            >
              <Phone className="h-4 w-4 mr-2" />
              Request Access
            </Button>
          </div>

          <p className={`text-xs ${darkMode ? 'text-gray-500' : 'text-gray-500'} mt-4`}>
            Your account type: <span className="font-medium">Sub User</span>
          </p>
        </CardContent>
      </Card>
    </div>
  );
}