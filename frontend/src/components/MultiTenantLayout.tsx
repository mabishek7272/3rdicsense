import { useState, useEffect } from 'react';
import {
  LayoutDashboard,
  Bell,
  LogIn,
  HelpCircle,
  Menu,
  X,
  LogOut,
  UserCircle,
  ChevronLeft,
  ChevronRight,
  Settings,
  Camera,
  Users,
  Shield,
  Moon,
  Sun,
  Zap
} from 'lucide-react';
import { Button } from './ui/button';
import { Badge } from './ui/badge';
import { MobileNavigation } from './MobileNavigation';
import NotificationBell from './NotificationBell';

interface MultiTenantLayoutProps {
  children: React.ReactNode;
  activeTab: string;
  onTabChange: (tab: string) => void;
  isAuthenticated?: boolean;
  user?: any;
  onShowAuth?: () => void;
  onShowSupport?: () => void;
  onLogout?: () => void;
  alertCount?: number;
  notifications?: any[];
  onMarkNotificationAsRead?: (id: string) => void;
  onMarkAllNotificationsAsRead?: () => void;
  onDeleteNotification?: (id: string) => void;
  showAgentOverlay?: boolean;
}

// Check if user has permission for a feature
const hasPermission = (user: any, feature: string, permission: string): boolean => {
  if (!user || user.accountType === 'parent') return true; // Parent users have all permissions
  
  const permissions = user.permissions;
  if (!permissions) return false;
  
  return permissions[feature]?.[permission] === true;
};

// Check if user can access management features
const canAccessManagement = (user: any): boolean => {
  return user?.accountType === 'parent';
};

// Desktop menu items with permission checks
const getMenuItems = (user: any) => {
  const baseItems = [
    {
      title: "Dashboard",
      url: "dashboard",
      icon: LayoutDashboard,
      requiresPermission: false
    },
    {
      title: "Cameras",
      url: "cameras",
      icon: Camera,
      requiresPermission: true,
      feature: "cameras",
      permission: "canView"
    },
    {
      title: "Alerts",
      url: "alerts",
      icon: Bell,
      requiresPermission: true,
      feature: "alerts", 
      permission: "canViewLive"
    }
  ];

  // Add Management tab only for parent users
  if (canAccessManagement(user)) {
    baseItems.push({
      title: "Management",
      url: "management",
      icon: Shield,
      requiresPermission: false
    });
  }

  baseItems.push({
    title: "Notifications",
    url: "notifications",
    icon: Bell,
    requiresPermission: false
  });

  return baseItems;
};

// Mobile navigation items
const getMobileMenuItems = (user: any) => {
  const items = [
    {
      title: "Dashboard",
      url: "dashboard",
      icon: LayoutDashboard,
    },
    {
      title: "Cameras",
      url: "cameras",
      icon: Camera,
    },
    {
      title: "Alerts",
      url: "alerts",
      icon: Bell,
    },
    {
      title: "Notifications",
      url: "notifications",
      icon: Bell,
    }
  ];

  // Add Management for parent users
  if (canAccessManagement(user)) {
    items.splice(3, 0, {
      title: "Management",
      url: "management",
      icon: Shield,
    });
  }

  items.push(
    {
      title: "Profile",
      url: "profile",
      icon: UserCircle,
    },
    {
      title: "Settings",
      url: "settings",
      icon: Settings,
    }
  );

  return items;
};

// Hamburger menu items
const getHamburgerMenuItems = (isAuthenticated: boolean, user: any) => {
  if (!isAuthenticated) {
    return [
      {
        title: "Support",
        url: "support",
        icon: HelpCircle,
      },
    ];
  }

  const items = [
    {
      title: "Settings",
      url: "settings",
      icon: Settings,
    },
    {
      title: "Profile",
      url: "profile",
      icon: UserCircle,
    }
  ];

  // Add Management for parent users
  if (canAccessManagement(user)) {
    items.unshift({
      title: "Management",
      url: "management",
      icon: Shield,
    });
  }

  items.push({
    title: "Support",
    url: "support",
    icon: HelpCircle,
  });

  return items;
};

export function MultiTenantLayout({
  children,
  activeTab,
  onTabChange,
  isAuthenticated = false,
  user,
  onShowAuth,
  onShowSupport,
  onLogout,
  alertCount = 0,
  notifications = [],
  onMarkNotificationAsRead = () => { },
  onMarkAllNotificationsAsRead = () => { },
  onDeleteNotification = () => { },
  showAgentOverlay = false
}: MultiTenantLayoutProps) {
  const [isHamburgerOpen, setIsHamburgerOpen] = useState(false);
  const [isSidebarCollapsed, setIsSidebarCollapsed] = useState(false);
  const [darkMode, setDarkMode] = useState(false);

  // Initialize theme mode from localStorage
  useEffect(() => {
    const savedTheme = localStorage.getItem('csense-theme');
    if (savedTheme) {
      setDarkMode(savedTheme === 'dark');
    } else {
      localStorage.setItem('csense-theme', 'light');
      document.dispatchEvent(new CustomEvent('themeChange', {
        detail: { theme: 'light' }
      }));
    }
  }, []);

  // Listen for navigation events from dashboard
  useEffect(() => {
    const handleNavigateToAlerts = (event: CustomEvent) => {
      const { usecase } = event.detail;
      onTabChange('alerts');
      console.log('🎯 Layout navigated to alerts with usecase:', usecase);
    };
    
    const handleNavigateToTab = (event: CustomEvent) => {
      const { tab } = event.detail;
      onTabChange(tab);
    };
    
    window.addEventListener('navigateToAlerts', handleNavigateToAlerts as EventListener);
    window.addEventListener('navigateToTab', handleNavigateToTab as EventListener);
    
    return () => {
      window.removeEventListener('navigateToAlerts', handleNavigateToAlerts as EventListener);
      window.removeEventListener('navigateToTab', handleNavigateToTab as EventListener);
    };
  }, [onTabChange]);

  // Save theme preference when it changes
  useEffect(() => {
    localStorage.setItem('csense-theme', darkMode ? 'dark' : 'light');
    if (darkMode) {
      document.body.classList.add('dark-theme');
    } else {
      document.body.classList.remove('dark-theme');
    }
  }, [darkMode]);

  // Toggle theme function
  const toggleTheme = () => {
    const newTheme = !darkMode ? 'dark' : 'light';
    setDarkMode(!darkMode);
    localStorage.setItem('csense-theme', newTheme);
    document.dispatchEvent(new CustomEvent('themeChange', {
      detail: { theme: newTheme }
    }));
  };

  // Get menu items based on user permissions
  const menuItems = getMenuItems(user);
  const mobileMenuItems = getMobileMenuItems(user);
  const hamburgerMenuItems = getHamburgerMenuItems(isAuthenticated, user);

  const handleTabClick = (url: string, item?: any) => {
    // Check permissions for restricted features
    if (item?.requiresPermission && user?.accountType === 'child') {
      if (!hasPermission(user, item.feature, item.permission)) {
        // Navigate to access restricted page
        onTabChange(`restricted-${item.feature}`);
        return;
      }
    }
    
    onTabChange(url);
  };

  const handleHamburgerItemClick = (url: string) => {
    if (url === 'support') {
      onShowSupport?.();
    } else {
      onTabChange(url);
    }
    setIsHamburgerOpen(false);
  };

  const handleHamburgerSignout = () => {
    setIsHamburgerOpen(false);
    onLogout?.();
  };

  const toggleHamburgerMenu = () => {
    setIsHamburgerOpen(!isHamburgerOpen);
  };

  return (
    <>
      {/* Mobile Header */}
      <div className={`fixed top-0 left-0 right-0 ${darkMode ? 'bg-gray-900 border-b border-gray-800' : 'bg-white border-b border-gray-200'} z-30 md:hidden`}>
        <div className="flex items-center justify-between p-4">
          <div className="flex items-center gap-3">
            <div className="h-8 w-8 bg-blue-600 rounded-lg flex items-center justify-center">
              <Zap className="h-5 w-5 text-white" />
            </div>
            <div>
              <h1 className={`${darkMode ? 'text-white' : 'text-gray-800'} font-semibold`}>C.S.E.N.S.E</h1>
              <p className={`text-xs ${darkMode ? 'text-gray-400' : 'text-gray-500'}`}>
                {user?.accountType === 'parent' ? 'Admin Account' : 'Sub User Account'}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            {/* Theme Toggle for Mobile */}
            <Button
              onClick={toggleTheme}
              className={`p-1 rounded-md ${darkMode ? 'bg-gray-800 text-yellow-400' : 'bg-gray-200 text-indigo-700'}`}
              aria-label={darkMode ? "Switch to light mode" : "Switch to dark mode"}
              size="sm"
            >
              {darkMode ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </Button>

            {/* Mobile Notification Bell */}
            {isAuthenticated && (
              <NotificationBell />
            )}

            {/* Alerts badge for mobile */}
            {alertCount > 0 && (
              <div className="relative">
                <Bell className="h-5 w-5 text-gray-400" />
                <Badge variant="destructive" className="absolute -top-2 -right-2 h-4 min-w-4 text-xs p-0 flex items-center justify-center">
                  {alertCount}
                </Badge>
              </div>
            )}

            {!isAuthenticated ? (
              <Button
                size="sm"
                onClick={onShowAuth}
                variant="ghost"
                className="text-gray-400 hover:text-white"
              >
                <LogIn className="h-4 w-4 mr-2" />
                Login
              </Button>
            ) : (
              <Button
                size="sm"
                variant="ghost"
                onClick={toggleHamburgerMenu}
                className="text-gray-400 hover:text-white z-40"
              >
                {isHamburgerOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
              </Button>
            )}
          </div>
        </div>

        {/* Mobile Hamburger Menu */}
        {isHamburgerOpen && isAuthenticated && (
          <div className={`absolute top-full left-0 right-0 ${darkMode ? 'bg-gray-900 border-b border-gray-800' : 'bg-white border-b border-gray-200 shadow-sm'} z-40`}>
            <div className="p-4 space-y-2">
              {/* User Info */}
              <div className={`p-3 rounded-lg ${darkMode ? 'bg-gray-800' : 'bg-gray-100'} mb-3`}>
                <div className="flex items-center gap-3">
                  <div className={`p-2 rounded-full ${user?.accountType === 'parent' ? 'bg-blue-600' : 'bg-green-600'}`}>
                    {user?.accountType === 'parent' ? 
                      <Shield className="h-4 w-4 text-white" /> : 
                      <Users className="h-4 w-4 text-white" />
                    }
                  </div>
                  <div>
                    <p className={`font-medium ${darkMode ? 'text-white' : 'text-gray-900'}`}>
                      {user?.profile?.name || user?.first_name || 'User'}
                    </p>
                    <p className={`text-xs ${darkMode ? 'text-gray-400' : 'text-gray-600'}`}>
                      {user?.accountType === 'parent' ? 'Administrator' : 'Sub User'}
                    </p>
                  </div>
                </div>
              </div>

              {hamburgerMenuItems.map((item) => (
                <button
                  key={item.title}
                  onClick={() => handleHamburgerItemClick(item.url)}
                  className={`w-full flex items-center gap-3 p-3 text-left rounded-lg transition-colors ${darkMode ? 'text-gray-300 hover:text-white hover:bg-gray-800' : 'text-gray-700 hover:text-gray-900 hover:bg-gray-100'}`}
                >
                  <item.icon className="h-4 w-4" />
                  <span>{item.title}</span>
                </button>
              ))}

              <div className={`border-t ${darkMode ? 'border-gray-700' : 'border-gray-300'} pt-2 mt-2`}>
                <button
                  onClick={handleHamburgerSignout}
                  className={`w-full flex items-center gap-3 p-3 text-left ${darkMode ? 'text-red-400 hover:text-red-300' : 'text-red-500 hover:text-red-600'} hover:bg-red-500/10 rounded-lg transition-colors`}
                >
                  <LogOut className="h-4 w-4" />
                  <span>Sign Out</span>
                </button>
              </div>
            </div>
          </div>
        )}

        {/* Non-authenticated mobile options */}
        {isHamburgerOpen && !isAuthenticated && (
          <div className={`absolute top-full left-0 right-0 ${darkMode ? 'bg-gray-900 border-b border-gray-800' : 'bg-white border-b border-gray-200 shadow-sm'} z-40`}>
            <div className="p-4">
              <button
                onClick={() => {
                  setIsHamburgerOpen(false);
                  onShowAuth?.();
                }}
                className={`w-full flex items-center gap-3 p-3 text-left ${darkMode ? 'text-blue-400 hover:text-blue-300' : 'text-blue-600 hover:text-blue-700'} hover:bg-blue-500/10 rounded-lg transition-colors`}
              >
                <LogIn className="h-4 w-4" />
                <span>Login / Sign Up</span>
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Desktop Layout */}
      <div className={`hidden md:flex min-h-screen w-full ${darkMode ? 'bg-gray-950' : 'bg-gray-50'}`}>
        {/* Collapsible Desktop Sidebar */}
        <div className={`${isSidebarCollapsed ? 'w-20' : 'w-72'} flex-shrink-0 transition-all duration-300 ease-in-out ${darkMode ? 'bg-gray-900 border-r border-gray-800' : 'bg-white border-r border-gray-200'} flex flex-col h-screen`}>
          {/* Sidebar Header */}
          <div className={`${isSidebarCollapsed ? 'p-3' : 'p-5'} border-b border-gray-800 relative`}>
            <div className={`flex items-center ${isSidebarCollapsed ? 'justify-center' : 'justify-between'}`}>
              {!isSidebarCollapsed && (
                <div className="flex items-center gap-3">
                  <div className="h-10 w-10 bg-blue-600 rounded-lg flex items-center justify-center flex-shrink-0">
                    <Zap className="h-6 w-6 text-white" />
                  </div>
                  <div className="overflow-hidden">
                    <h2 className={`${darkMode ? 'text-white' : 'text-gray-800'} text-lg font-semibold`}>C.S.E.N.S.E</h2>
                    <p className={`text-sm ${darkMode ? 'text-gray-400' : 'text-gray-500'}`}>
                      {user?.accountType === 'parent' ? 'Admin Panel' : 'Sub User Panel'}
                    </p>
                  </div>
                </div>
              )}

              {isSidebarCollapsed && (
                <div className="h-12 w-12 bg-blue-600 rounded-lg flex items-center justify-center flex-shrink-0">
                  <Zap className="h-7 w-7 text-white" />
                </div>
              )}

              {/* Collapse Toggle Button */}
              <Button
                size="sm"
                variant="ghost"
                onClick={() => setIsSidebarCollapsed(!isSidebarCollapsed)}
                className={`text-gray-400 hover:text-white transition-all ${isSidebarCollapsed
                  ? 'absolute -right-4 top-1/2 transform -translate-y-1/2 h-8 w-8 p-0 bg-gray-800 border border-gray-700 rounded-full hover:bg-gray-700 z-20'
                  : 'p-2 h-9 w-9 hover:bg-gray-800 rounded-lg'
                  }`}
              >
                {isSidebarCollapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-5 w-5" />}
              </Button>
            </div>
          </div>

          {/* User Info Section */}
          {!isSidebarCollapsed && isAuthenticated && (
            <div className={`p-4 border-b ${darkMode ? 'border-gray-800' : 'border-gray-200'}`}>
              <div className="flex items-center gap-3">
                <div className={`p-2 rounded-full ${user?.accountType === 'parent' ? 'bg-blue-600' : 'bg-green-600'}`}>
                  {user?.accountType === 'parent' ? 
                    <Shield className="h-4 w-4 text-white" /> : 
                    <Users className="h-4 w-4 text-white" />
                  }
                </div>
                <div className="flex-1 min-w-0">
                  <p className={`font-medium ${darkMode ? 'text-white' : 'text-gray-900'} truncate`}>
                    {user?.profile?.name || user?.first_name || 'User'}
                  </p>
                  <p className={`text-xs ${darkMode ? 'text-gray-400' : 'text-gray-600'}`}>
                    {user?.accountType === 'parent' ? 'Administrator' : 'Sub User'}
                  </p>
                </div>
              </div>
            </div>
          )}

          {/* Sidebar Navigation */}
          <div className="flex-1 py-5 min-h-0">
            <nav className={`space-y-2 ${isSidebarCollapsed ? 'px-2' : 'px-3'} h-full`}>
              {menuItems.map((item) => {
                const isRestricted = item.requiresPermission && 
                  user?.accountType === 'child' && 
                  !hasPermission(user, item.feature || '', item.permission || '');

                return (
                  <button
                    key={item.title}
                    onClick={() => handleTabClick(item.url, item)}
                    className={`w-full flex items-center gap-4 rounded-lg transition-colors ${
                      activeTab === item.url || activeTab === `restricted-${item.feature}`
                        ? 'bg-blue-600 text-white'
                        : darkMode
                          ? 'text-gray-300 hover:text-white hover:bg-gray-800'
                          : 'text-gray-600 hover:text-gray-800 hover:bg-gray-100'
                    } ${isSidebarCollapsed
                      ? 'justify-center p-4 mx-1'
                      : 'px-4 py-3'
                    } ${isRestricted ? 'opacity-60' : ''}`}
                    title={isSidebarCollapsed ? item.title : ''}
                  >
                    <item.icon className={`${isSidebarCollapsed ? 'h-7 w-7' : 'h-6 w-6'} flex-shrink-0`} />
                    {!isSidebarCollapsed && (
                      <>
                        <span className="text-base font-medium">{item.title}</span>
                        {isRestricted && (
                          <Badge variant="outline" className="ml-auto text-xs">
                            Restricted
                          </Badge>
                        )}
                        {item.url === 'alerts' && alertCount > 0 && (
                          <Badge variant="destructive" className="ml-auto h-6 min-w-6 text-sm">
                            {alertCount}
                          </Badge>
                        )}
                      </>
                    )}
                  </button>
                );
              })}

              {/* Desktop Profile - only for authenticated users */}
              {isAuthenticated && (
                <button
                  onClick={() => onTabChange('profile')}
                  className={`w-full flex items-center gap-4 rounded-lg transition-colors ${activeTab === 'profile'
                    ? 'bg-blue-600 text-white'
                    : darkMode
                      ? 'text-gray-300 hover:text-white hover:bg-gray-800'
                      : 'text-gray-600 hover:text-gray-800 hover:bg-gray-100'
                    } ${isSidebarCollapsed
                      ? 'justify-center p-4 mx-1'
                      : 'px-4 py-3'
                    }`}
                  title={isSidebarCollapsed ? 'Profile' : ''}
                >
                  <UserCircle className={`${isSidebarCollapsed ? 'h-7 w-7' : 'h-6 w-6'} flex-shrink-0`} />
                  {!isSidebarCollapsed && <span className="text-base font-medium">Profile</span>}
                </button>
              )}

              {/* Desktop Settings - after Profile */}
              {isAuthenticated && (
                <button
                  onClick={() => onTabChange('settings')}
                  className={`w-full flex items-center gap-4 rounded-lg transition-colors ${activeTab === 'settings'
                    ? 'bg-blue-600 text-white'
                    : darkMode
                      ? 'text-gray-300 hover:text-white hover:bg-gray-800'
                      : 'text-gray-600 hover:text-gray-800 hover:bg-gray-100'
                    } ${isSidebarCollapsed
                      ? 'justify-center p-4 mx-1'
                      : 'px-4 py-3'
                    }`}
                  title={isSidebarCollapsed ? 'Settings' : ''}
                >
                  <Settings className={`${isSidebarCollapsed ? 'h-7 w-7' : 'h-6 w-6'} flex-shrink-0`} />
                  {!isSidebarCollapsed && <span className="text-base font-medium">Settings</span>}
                </button>
              )}
            </nav>
          </div>

          {/* Sidebar Footer */}
          <div className={`${darkMode ? 'border-t border-gray-800' : 'border-t border-gray-200'} ${isSidebarCollapsed ? 'p-3' : 'p-5'} space-y-4`}>
            {/* System Status */}
            {isAuthenticated && !isSidebarCollapsed && (
              <div className={`text-sm ${darkMode ? 'text-gray-500' : 'text-gray-500'}`}>
                System Status: <span className="text-green-500 font-medium">Online</span>
              </div>
            )}

            {/* Non-authenticated login button */}
            {!isAuthenticated && (
              <Button
                variant="outline"
                size="sm"
                onClick={onShowAuth}
                className={`border-blue-500/50 text-blue-400 hover:text-blue-300 hover:bg-blue-500/10 hover:border-blue-400 ${isSidebarCollapsed ? 'w-12 h-12 p-0 mx-auto' : 'w-full h-11'
                  }`}
                title={isSidebarCollapsed ? 'Login' : ''}
              >
                <LogIn className={`${isSidebarCollapsed ? 'h-5 w-5' : 'h-4 w-4'}`} />
                {!isSidebarCollapsed && <span className="ml-2 text-sm font-medium">Login</span>}
              </Button>
            )}

            {/* Desktop Support Button - always show for authenticated users */}
            {isAuthenticated && (
              <Button
                variant="outline"
                size="sm"
                onClick={onShowSupport}
                className={`${darkMode ? 'border-gray-700 text-gray-400 hover:text-white hover:bg-gray-800' : 'border-gray-300 text-gray-600 hover:text-gray-900 hover:bg-gray-100'} ${isSidebarCollapsed ? 'w-12 h-12 p-0 mx-auto' : 'w-full h-11'
                  }`}
                title={isSidebarCollapsed ? 'Support' : ''}
              >
                <HelpCircle className={`${isSidebarCollapsed ? 'h-5 w-5' : 'h-4 w-4'}`} />
                {!isSidebarCollapsed && <span className="ml-2 text-sm font-medium">Support</span>}
              </Button>
            )}

            {/* Desktop Signout Button - Red color at bottom */}
            {isAuthenticated && (
              <Button
                variant="outline"
                size="sm"
                onClick={onLogout}
                className={`${darkMode ? 'border-red-500/50 text-red-400 hover:text-red-300' : 'border-red-500/50 text-red-500 hover:text-red-600'} hover:bg-red-500/10 hover:border-red-400 ${isSidebarCollapsed ? 'w-12 h-12 p-0 mx-auto' : 'w-full h-11'
                  }`}
                title={isSidebarCollapsed ? 'Sign Out' : ''}
              >
                <LogOut className={`${isSidebarCollapsed ? 'h-5 w-5' : 'h-4 w-4'}`} />
                {!isSidebarCollapsed && <span className="ml-2 text-sm font-medium">Sign Out</span>}
              </Button>
            )}
          </div>
        </div>

        {/* Main Content */}
        <main className={`flex-1 flex flex-col ${darkMode ? 'bg-gray-950' : 'bg-white'} min-w-0 h-screen overflow-hidden`}>
          {/* Desktop Top Bar with Notifications */}
          {isAuthenticated && (
            <div className={`flex justify-end items-center p-4 ${darkMode ? 'bg-gray-900/50 border-b border-gray-800' : 'bg-white/90 border-b border-gray-200'}`}>
              <Button
                onClick={toggleTheme}
                className={`p-2 rounded-md mr-2 ${darkMode ? 'bg-gray-800 text-yellow-400 hover:bg-gray-700' : 'bg-gray-200 text-indigo-700 hover:bg-gray-300'}`}
                aria-label={darkMode ? "Switch to light mode" : "Switch to dark mode"}
                size="sm"
              >
                {darkMode ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
              </Button>

              <NotificationBell />
            </div>
          )}

          <div className="flex-1 overflow-auto">
            {children}
          </div>
        </main>
      </div>

      {/* Mobile Layout */}
      <div className={`md:hidden min-h-screen w-full ${darkMode ? 'bg-gray-950' : 'bg-white'}`}>
        <main className="pt-20 pb-20 h-screen overflow-auto">
          <div className="h-full">
            {children}
          </div>
        </main>
      </div>

      {/* Mobile Bottom Navigation */}
      <MobileNavigation
        activeTab={activeTab}
        onTabChange={onTabChange}
        alertCount={alertCount}
        menuItems={mobileMenuItems}
        darkMode={darkMode}
      />
    </>
  );
}