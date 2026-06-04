import { useState } from 'react';
import {
  LayoutDashboard,
  Camera,
  Settings,
  History,
  Bell,
  Shield,
  Zap,
  LogIn,
  HelpCircle,
  Menu,
  X,
  LogOut,
  UserCircle,
  ChevronLeft,
  ChevronRight
} from 'lucide-react';
import { Button } from './ui/button';
import { Badge } from './ui/badge';
import { MobileNavigation } from './MobileNavigation';
import NotificationBell from './NotificationBell';

interface CSENSELayoutProps {
  children: React.ReactNode;
  activeTab: string;
  onTabChange: (tab: string) => void;
  isAuthenticated?: boolean;
  user?: any;
  onShowAuth?: () => void;
  onShowSupport?: () => void;
  onLogout?: () => void;
  alertCount?: number;
}

// Desktop menu items
const menuItems = [
  {
    title: "Dashboard",
    url: "dashboard",
    icon: LayoutDashboard,
  },
  {
    title: "Live Cameras",
    url: "cameras",
    icon: Camera,
  },
  {
    title: "Detection Controls",
    url: "detection",
    icon: Shield,
  },
  {
    title: "Camera Config",
    url: "config",
    icon: Settings,
  },
  {
    title: "Alerts",
    url: "alerts",
    icon: Bell,
  },
];

// Detection types for status display
const detectionTypes = [
  { name: 'Fall Detection', color: 'bg-green-500' },
  { name: 'Fire/Smoke', color: 'bg-orange-500' },
  { name: 'ANPR', color: 'bg-blue-500' },
];

// Mobile navigation items
const mobileMenuItems = [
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
    title: "Detection",
    url: "detection",
    icon: Shield,
  },
  {
    title: "Alerts",
    url: "alerts",
    icon: Bell,
  },
];

// Hamburger menu items
const getHamburgerMenuItems = (isAuthenticated: boolean) => {
  if (!isAuthenticated) {
    return [
      {
        title: "Support",
        url: "support",
        icon: HelpCircle,
      },
    ];
  }

  return [
    {
      title: "History",
      url: "history",
      icon: History,
    },
    {
      title: "Profile",
      url: "profile",
      icon: UserCircle,
    },
    {
      title: "Support",
      url: "support",
      icon: HelpCircle,
    },
  ];
};

export function CSENSELayout({
  children,
  activeTab,
  onTabChange,
  isAuthenticated = false,
  user,
  onShowAuth,
  onShowSupport,
  onLogout,
  alertCount = 0
}: CSENSELayoutProps) {
  const [isHamburgerOpen, setIsHamburgerOpen] = useState(false);
  const [isSidebarCollapsed, setIsSidebarCollapsed] = useState(false);

  // Use unused props to avoid warnings
  console.log('Layout props:', { user });

  // Get hamburger menu items based on authentication status
  const hamburgerMenuItems = getHamburgerMenuItems(isAuthenticated);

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
      <div className="fixed top-0 left-0 right-0 bg-gray-900 border-b border-gray-800 z-30 md:hidden">
        <div className="flex items-center justify-between p-4">
          <div className="flex items-center gap-3">
            <div className="h-8 w-8 bg-blue-600 rounded-lg flex items-center justify-center">
              <Zap className="h-5 w-5 text-white" />
            </div>
            <div>
              <h1 className="text-white font-semibold">C.S.E.N.S.E</h1>
              <p className="text-xs text-gray-400">Smart CCTV System</p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            {/* Mobile Notification Bell */}
            {isAuthenticated && (
              <NotificationBell />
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
          <div className="absolute top-full left-0 right-0 bg-gray-900 border-b border-gray-800 z-40">
            <div className="p-4 space-y-2">
              {hamburgerMenuItems.map((item) => (
                <button
                  key={item.title}
                  onClick={() => handleHamburgerItemClick(item.url)}
                  className="w-full flex items-center gap-3 p-3 text-left text-gray-300 hover:text-white hover:bg-gray-800 rounded-lg transition-colors"
                >
                  <item.icon className="h-4 w-4" />
                  <span>{item.title}</span>
                </button>
              ))}

              <div className="border-t border-gray-700 pt-2 mt-2">
                <button
                  onClick={handleHamburgerSignout}
                  className="w-full flex items-center gap-3 p-3 text-left text-red-400 hover:text-red-300 hover:bg-red-500/10 rounded-lg transition-colors"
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
          <div className="absolute top-full left-0 right-0 bg-gray-900 border-b border-gray-800 z-40">
            <div className="p-4">
              <button
                onClick={() => {
                  setIsHamburgerOpen(false);
                  onShowAuth?.();
                }}
                className="w-full flex items-center gap-3 p-3 text-left text-blue-400 hover:text-blue-300 hover:bg-blue-500/10 rounded-lg transition-colors"
              >
                <LogIn className="h-4 w-4" />
                <span>Login / Sign Up</span>
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Desktop Layout */}
      <div className="hidden md:flex min-h-screen w-full bg-gray-950">
        {/* Collapsible Desktop Sidebar */}
        <div className={`${isSidebarCollapsed ? 'w-28' : 'w-72'} flex-shrink-0 transition-all duration-300 ease-in-out bg-gray-900 border-r border-gray-800 flex flex-col h-full`}>
          {/* Sidebar Header */}
          <div className={`${isSidebarCollapsed ? 'p-2' : 'p-4'} border-b border-gray-800`}>
            <div className={`flex items-center ${isSidebarCollapsed ? 'justify-center' : 'justify-between'}`}>
              {!isSidebarCollapsed && (
                <div className="flex items-center gap-2">
                  <div className="h-8 w-8 bg-blue-600 rounded-lg flex items-center justify-center flex-shrink-0">
                    <Zap className="h-5 w-5 text-white" />
                  </div>
                  <div className="overflow-hidden">
                    <h2 className="text-white text-sm font-semibold">C.S.E.N.S.E</h2>
                    <p className="text-xs text-gray-400">Smart CCTV System</p>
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
                className={`text-gray-400 hover:text-white transition-all z-10 ${isSidebarCollapsed
                  ? 'absolute top-2 -right-3 h-8 w-8 p-0 bg-gray-800 border border-gray-600 rounded-full shadow-lg hover:bg-gray-700'
                  : 'p-1 h-8 w-8'
                  }`}
              >
                {isSidebarCollapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
              </Button>
            </div>
          </div>

          {/* Sidebar Navigation */}
          <div className="flex-1 py-4">
            <nav className={`space-y-1 ${isSidebarCollapsed ? 'px-0' : 'px-2'}`}>
              {menuItems.map((item) => (
                <button
                  key={item.title}
                  onClick={() => onTabChange(item.url)}
                  className={`w-full flex items-center gap-3 rounded-lg transition-colors ${activeTab === item.url
                    ? 'bg-blue-600 text-white'
                    : 'text-gray-300 hover:text-white hover:bg-gray-800'
                    } ${isSidebarCollapsed
                      ? 'justify-center p-2 mx-1'
                      : 'px-3 py-2'
                    }`}
                  title={isSidebarCollapsed ? item.title : ''}
                >
                  <item.icon className={`${isSidebarCollapsed ? 'h-5 w-5' : 'h-5 w-5'} flex-shrink-0`} />
                  {!isSidebarCollapsed && (
                    <>
                      <span className="text-sm font-medium">{item.title}</span>
                      {item.url === 'alerts' && alertCount > 0 && (
                        <Badge variant="destructive" className="ml-auto h-5 min-w-5 text-xs">
                          {alertCount}
                        </Badge>
                      )}
                    </>
                  )}
                </button>
              ))}

              {/* Desktop History */}
              <button
                onClick={() => onTabChange('history')}
                className={`w-full flex items-center gap-3 rounded-lg transition-colors ${activeTab === 'history'
                  ? 'bg-blue-600 text-white'
                  : 'text-gray-300 hover:text-white hover:bg-gray-800'
                  } ${isSidebarCollapsed
                    ? 'justify-center p-3 mx-1'
                    : 'px-3 py-2'
                  }`}
                title={isSidebarCollapsed ? 'History' : ''}
              >
                <History className={`${isSidebarCollapsed ? 'h-6 w-6' : 'h-5 w-5'} flex-shrink-0`} />
                {!isSidebarCollapsed && <span className="text-sm font-medium">History</span>}
              </button>

              {/* Desktop Profile - only for authenticated users */}
              {isAuthenticated && (
                <button
                  onClick={() => onTabChange('profile')}
                  className={`w-full flex items-center gap-3 rounded-lg transition-colors ${activeTab === 'profile'
                    ? 'bg-blue-600 text-white'
                    : 'text-gray-300 hover:text-white hover:bg-gray-800'
                    } ${isSidebarCollapsed
                      ? 'justify-center p-3 mx-1'
                      : 'px-3 py-2'
                    }`}
                  title={isSidebarCollapsed ? 'Profile' : ''}
                >
                  <UserCircle className={`${isSidebarCollapsed ? 'h-6 w-6' : 'h-5 w-5'} flex-shrink-0`} />
                  {!isSidebarCollapsed && <span className="text-sm font-medium">Profile</span>}
                </button>
              )}
            </nav>

            {/* Detection Status */}
            {isAuthenticated && !isSidebarCollapsed && (
              <div className="mt-6 px-4">
                <h3 className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-3">Detection Status</h3>
                <div className="space-y-2">
                  {detectionTypes.map((detection) => (
                    <div key={detection.name} className="flex items-center justify-between text-sm">
                      <div className="flex items-center gap-2">
                        <div className={`h-2 w-2 rounded-full ${detection.color}`} />
                        <span className="text-gray-300 text-xs">{detection.name}</span>
                      </div>
                      <span className="text-green-400 text-xs">Active</span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>

          {/* Sidebar Footer */}
          <div className={`border-t border-gray-800 ${isSidebarCollapsed ? 'p-2' : 'p-4'} space-y-3`}>
            {/* System Status */}
            {isAuthenticated && !isSidebarCollapsed && (
              <div className="text-xs text-gray-500">
                System Status: <span className="text-green-400">Online</span>
              </div>
            )}

            {/* Non-authenticated login button */}
            {!isAuthenticated && (
              <Button
                variant="outline"
                size="sm"
                onClick={onShowAuth}
                className={`border-blue-500/50 text-blue-400 hover:text-blue-300 hover:bg-blue-500/10 hover:border-blue-400 ${isSidebarCollapsed ? 'w-12 h-12 p-0 mx-auto' : 'w-full'
                  }`}
                title={isSidebarCollapsed ? 'Login' : ''}
              >
                <LogIn className={`${isSidebarCollapsed ? 'h-5 w-5' : 'h-3 w-3'}`} />
                {!isSidebarCollapsed && <span className="ml-2">Login</span>}
              </Button>
            )}

            {/* Desktop Support Button - only for authenticated users */}
            {isAuthenticated && (
              <Button
                variant="outline"
                size="sm"
                onClick={onShowSupport}
                className={`border-gray-700 text-gray-400 hover:text-white ${isSidebarCollapsed ? 'w-12 h-12 p-0 mx-auto' : 'w-full'
                  }`}
                title={isSidebarCollapsed ? 'Support' : ''}
              >
                <HelpCircle className={`${isSidebarCollapsed ? 'h-5 w-5' : 'h-3 w-3'}`} />
                {!isSidebarCollapsed && <span className="ml-2">Support</span>}
              </Button>
            )}

            {/* Desktop Signout Button - Red color at bottom */}
            {isAuthenticated && (
              <Button
                variant="outline"
                size="sm"
                onClick={onLogout}
                className={`border-red-500/50 text-red-400 hover:text-red-300 hover:bg-red-500/10 hover:border-red-400 ${isSidebarCollapsed ? 'w-12 h-12 p-0 mx-auto' : 'w-full'
                  }`}
                title={isSidebarCollapsed ? 'Sign Out' : ''}
              >
                <LogOut className={`${isSidebarCollapsed ? 'h-5 w-5' : 'h-3 w-3'}`} />
                {!isSidebarCollapsed && <span className="ml-2">Sign Out</span>}
              </Button>
            )}
          </div>
        </div>

        {/* Main Content */}
        <main className="flex-1 flex flex-col bg-gray-950 min-w-0 h-screen overflow-hidden">
          {/* Desktop Top Bar with Notifications */}
          {isAuthenticated && (
            <div className="flex justify-end items-center p-4 bg-gray-900/50 border-b border-gray-800">
              <NotificationBell />
            </div>
          )}
          
          <div className="flex-1 overflow-auto">
            {children}
          </div>
        </main>
      </div>

      {/* Mobile Layout */}
      <div className="md:hidden min-h-screen w-full bg-gray-950">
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
      />
    </>
  );
}
