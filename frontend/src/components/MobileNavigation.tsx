import {
  LayoutDashboard,
  Camera,
  History,
  Bell
} from 'lucide-react';

interface MenuItem {
  title: string;
  url: string;
  icon: any;
}

interface MobileNavigationProps {
  activeTab: string;
  onTabChange: (tab: string) => void;
  alertCount: number;
  menuItems?: MenuItem[];
  darkMode?: boolean; // Add darkMode prop
}

console.log('Mobile navigation icons:', { History });

const defaultMenuItems = [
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
    title: "History",
    url: "history",
    icon: History,
  },
  {
    title: "Alerts",
    url: "alerts",
    icon: Bell,
  },
];

export function MobileNavigation({
  activeTab,
  onTabChange,
  alertCount,
  menuItems = defaultMenuItems,
  darkMode = false
}: MobileNavigationProps) {
  return (
    <div className={`fixed bottom-0 left-0 right-0 ${darkMode ? 'bg-gray-900 border-t border-gray-800' : 'bg-white border-t border-gray-200 shadow-md'} z-20 md:hidden`}>
      <div className="flex items-center justify-around py-2">
        {menuItems.map((item) => {
          const isActive = activeTab === item.url;
          return (
            <button
              key={item.url}
              onClick={() => onTabChange(item.url)}
              className={`flex flex-col items-center justify-center p-2 min-w-0 relative ${isActive
                  ? 'text-blue-500'
                  : darkMode
                    ? 'text-gray-400 hover:text-white'
                    : 'text-gray-500 hover:text-gray-700'
                }`}
            >
              <item.icon className="h-5 w-5 mb-1" />
              <span className="text-xs truncate max-w-full">{item.title}</span>
              {item.url === 'alerts' && alertCount > 0 && (
                <div className="absolute -top-1 -right-1 h-4 w-4 bg-red-500 rounded-full flex items-center justify-center">
                  <span className="text-xs text-white">{alertCount}</span>
                </div>
              )}
            </button>
          );
        })}
      </div>
    </div>
  );
}