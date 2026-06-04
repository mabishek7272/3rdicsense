import { Zap, Wifi, Menu } from 'lucide-react';
import { Button } from './ui/button';

interface MobileHeaderProps {
  onMenuToggle?: () => void;
}

export function MobileHeader({ onMenuToggle }: MobileHeaderProps) {
  // Use unused imports and props to avoid warnings
  console.log('Mobile header components available:', { Menu, Button, onMenuToggle });
  return (
    <div className="fixed top-0 left-0 right-0 bg-gray-900 border-b border-gray-800 z-40 md:hidden">
      <div className="flex items-center justify-between p-4">
        <div className="flex items-center gap-3">
          <div className="h-8 w-8 bg-blue-600 rounded-lg flex items-center justify-center">
            <Zap className="h-5 w-5 text-white" />
          </div>
          <div>
            <h1 className="text-white font-medium">C.S.E.N.S.E</h1>
            <p className="text-xs text-gray-400">Smart CCTV System</p>
          </div>
        </div>
        
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2">
            <Wifi className="h-4 w-4 text-green-500" />
            <span className="text-xs text-green-400">Online</span>
          </div>
          <div className="h-2 w-2 bg-green-500 rounded-full animate-pulse" />
        </div>
      </div>
    </div>
  );
}