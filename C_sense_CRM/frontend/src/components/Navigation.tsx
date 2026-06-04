import React from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { toast } from 'react-hot-toast';
import { useAuth } from '@/hooks/useAuth';

type ColorType = 'blue' | 'green' | 'purple' | 'red';

interface NavigationItem {
  path: string;
  label: string;
  icon: string;
  color: ColorType;
}

const Navigation: React.FC = () => {
  const { user, logout } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();
  const [isLoggingOut, setIsLoggingOut] = React.useState(false);

  const getNavigationItems = (): NavigationItem[] => {
    const baseItems: NavigationItem[] = [
      { 
        path: '/dashboard', 
        label: 'Dashboard', 
        icon: 'M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2zm0 0V9a2 2 0 012-2h14a2 2 0 012 2v10a2 2 0 01-2 2H5a2 2 0 01-2-2V7z',
        color: 'blue'
      },
      { 
        path: '/customers', 
        label: 'Customers', 
        icon: 'M12 4.354a4 4 0 110 5.292M15 21H3v-1a6 6 0 0112 0v1zm0 0h6v-1a6 6 0 00-9-5.197m13.5-9a2.5 2.5 0 11-5 0 2.5 2.5 0 015 0z',
        color: 'green'
      },
      { 
        path: '/devices', 
        label: 'Devices', 
        icon: 'M9 3v2m6-2v2M9 19v2m6-2v2M5 9H3m2 6H3m18-6h-2m2 6h-2M7 19h10a2 2 0 002-2V7a2 2 0 00-2-2H7a2 2 0 00-2 2v10a2 2 0 002 2zM9 9h6v6H9V9z',
        color: 'purple'
      },
      { 
        path: '/alerts', 
        label: 'Alerts', 
        icon: 'M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-2.5L13.732 4c-.77-.833-1.964-.833-2.732 0L3.732 16.5c-.77.833.192 2.5 1.732 2.5z',
        color: 'red'
      },
      { 
        path: '/usecases', 
        label: 'Use Cases', 
        icon: 'M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z',
        color: 'purple'
      }
    ];

    // Add resellers tab only for admin users
    if (user?.email === 'admin@csense.ai') {
      baseItems.splice(2, 0, {
        path: '/resellers',
        label: 'Resellers',
        icon: 'M19 21V5a2 2 0 00-2-2H7a2 2 0 00-2 2v16m14 0h2m-2 0h-5m-9 0H3m2 0h5M9 7h1m-1 4h1m4-4h1m-1 4h1m-5 10v-5a1 1 0 011-1h2a1 1 0 011 1v5m-4 0h4',
        color: 'purple'
      });
    }

    return baseItems;
  };

  const navigationItems = getNavigationItems();

  const isActive = (path: string) => {
    return location.pathname === path;
  };

  const getActiveStyles = (item: NavigationItem) => {
    if (isActive(item.path)) {
      const styles: Record<ColorType, string> = {
        blue: 'border-blue-500 text-blue-700 bg-blue-50 shadow-sm',
        green: 'border-green-500 text-green-700 bg-green-50 shadow-sm',
        purple: 'border-purple-500 text-purple-700 bg-purple-50 shadow-sm',
        red: 'border-red-500 text-red-700 bg-red-50 shadow-sm'
      };
      return styles[item.color];
    }
    return 'border-transparent text-gray-600 hover:text-gray-800 hover:border-gray-300 hover:bg-gray-100';
  };

  const getIconStyles = (item: NavigationItem) => {
    if (isActive(item.path)) {
      const styles: Record<ColorType, string> = {
        blue: 'text-blue-700',
        green: 'text-green-700', 
        purple: 'text-purple-700',
        red: 'text-red-700'
      };
      return styles[item.color];
    }
    return 'text-gray-500 group-hover:text-gray-700';
  };

  const handleLogout = async () => {
    setIsLoggingOut(true);
    try {
      logout();
      toast.success('Signed out successfully');
      // Small delay to ensure state is updated
      await new Promise(resolve => setTimeout(resolve, 100));
      navigate('/login', { replace: true });
    } catch (error) {
      console.error('Logout error:', error);
      toast.error('Failed to sign out');
    } finally {
      setIsLoggingOut(false);
    }
  };

  return (
    <nav className="bg-white shadow-lg border-b border-gray-200 sticky top-0 z-50">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex justify-between items-center h-16 w-full">
          <div className="flex items-center h-16 min-w-0">
            <div className="flex-shrink-0 flex items-center h-full min-w-fit">
              <div className="flex items-center">
                <div className="w-8 h-8 bg-gradient-to-r from-blue-500 to-purple-600 rounded-lg flex items-center justify-center mr-3 flex-shrink-0">
                  <span className="text-white font-bold text-sm">C</span>
                </div>
                <h1 className="text-xl font-bold bg-gradient-to-r from-gray-900 to-gray-600 bg-clip-text text-transparent whitespace-nowrap flex-shrink-0">
                  Csense CRM
                </h1>
              </div>
            </div>
            <div className="hidden sm:ml-8 sm:flex sm:items-center sm:space-x-1 h-16">
              {navigationItems.map((item) => (
                <Link
                  key={item.path}
                  to={item.path}
                  className={`group ${getActiveStyles(item)} flex items-center px-4 h-16 border-b-3 text-sm font-medium transition-all duration-300 ease-in-out transform hover:scale-105 relative overflow-hidden`}
                >
                  {/* Background animation */}
                  <div className={`absolute inset-0 ${isActive(item.path) ? 'opacity-100' : 'opacity-0'} transition-opacity duration-300 rounded-t-lg`}>
                    <div className={`w-full h-full bg-gradient-to-b ${
                      item.color === 'blue' ? 'from-blue-50 to-blue-100' :
                      item.color === 'green' ? 'from-green-50 to-green-100' :
                      item.color === 'purple' ? 'from-purple-50 to-purple-100' :
                      'from-red-50 to-red-100'
                    } rounded-t-lg`}></div>
                  </div>
                  
                  <svg 
                    className={`relative mr-2 h-4 w-4 ${getIconStyles(item)} transition-all duration-300 ${isActive(item.path) ? 'animate-pulse' : ''}`}
                    fill="none" 
                    stroke="currentColor" 
                    viewBox="0 0 24 24"
                  >
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d={item.icon} />
                  </svg>
                  <span className="relative font-medium">{item.label}</span>
                  
                  {isActive(item.path) && (
                    <>
                      <div className={`relative ml-2 w-2 h-2 rounded-full animate-pulse ${
                        item.color === 'blue' ? 'bg-blue-500' :
                        item.color === 'green' ? 'bg-green-500' :
                        item.color === 'purple' ? 'bg-purple-500' :
                        'bg-red-500'
                      }`}></div>
                      {/* Active indicator line */}
                      <div className={`absolute bottom-0 left-0 right-0 h-1 ${
                        item.color === 'blue' ? 'bg-blue-500' :
                        item.color === 'green' ? 'bg-green-500' :
                        item.color === 'purple' ? 'bg-purple-500' :
                        'bg-red-500'
                      } rounded-t-sm shadow-sm`}></div>
                    </>
                  )}
                </Link>
              ))}
            </div>
          </div>
          
          {/* User Actions */}
          <div className="flex items-center space-x-4 h-16">
            <div className="flex items-center space-x-3">
              <div className="w-8 h-8 bg-gradient-to-r from-gray-400 to-gray-600 rounded-full flex items-center justify-center">
                <span className="text-white font-medium text-sm">
                  {user?.full_name?.charAt(0)?.toUpperCase() || 'U'}
                </span>
              </div>
              <span className="text-sm text-gray-700 hidden sm:block">
                Welcome, <span className="font-medium">{user?.full_name}</span>
              </span>
            </div>
            <button
              onClick={handleLogout}
              disabled={isLoggingOut}
              className="inline-flex items-center px-3 py-2 border border-gray-300 shadow-sm text-sm leading-4 font-medium rounded-md text-gray-700 bg-white hover:bg-red-50 hover:border-red-300 hover:text-red-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-red-500 transition-all duration-200 transform hover:scale-105 disabled:opacity-50 disabled:cursor-not-allowed disabled:transform-none"
            >
              {isLoggingOut ? (
                <>
                  <svg className="animate-spin mr-2 h-4 w-4" fill="none" viewBox="0 0 24 24">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                  </svg>
                  Signing out...
                </>
              ) : (
                <>
                  <svg className="mr-2 h-4 w-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1" />
                  </svg>
                  Sign out
                </>
              )}
            </button>
          </div>
        </div>
      </div>

      {/* Mobile Navigation */}
      <div className="sm:hidden border-t border-gray-200">
        <div className="pt-2 pb-3 space-y-1 bg-gray-50">
          {navigationItems.map((item) => (
            <Link
              key={item.path}
              to={item.path}
              className={`${
                isActive(item.path)
                  ? `${item.color === 'blue' ? 'bg-blue-50 border-blue-500 text-blue-700' :
                       item.color === 'green' ? 'bg-green-50 border-green-500 text-green-700' :
                       item.color === 'purple' ? 'bg-purple-50 border-purple-500 text-purple-700' :
                       'bg-red-50 border-red-500 text-red-700'} shadow-sm`
                  : 'border-transparent text-gray-600 hover:bg-gray-100 hover:border-gray-300 hover:text-gray-800'
              } block pl-4 pr-4 py-3 border-l-4 text-base font-medium transition-all duration-300 ease-in-out transform hover:translate-x-1`}
            >
              <div className="flex items-center justify-between">
                <div className="flex items-center">
                  <svg 
                    className={`mr-3 h-5 w-5 ${getIconStyles(item)} transition-colors duration-300`}
                    fill="none" 
                    stroke="currentColor" 
                    viewBox="0 0 24 24"
                  >
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d={item.icon} />
                  </svg>
                  <span className="font-medium">{item.label}</span>
                </div>
                {isActive(item.path) && (
                  <div className={`w-2 h-2 rounded-full animate-pulse ${
                    item.color === 'blue' ? 'bg-blue-600' :
                    item.color === 'green' ? 'bg-green-600' :
                    item.color === 'purple' ? 'bg-purple-600' :
                    'bg-red-600'
                  }`}></div>
                )}
              </div>
            </Link>
          ))}
        </div>
      </div>
    </nav>
  );
};

export default Navigation;
