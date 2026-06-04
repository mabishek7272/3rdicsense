import React from 'react';
import { Loader2, Camera, Wifi, Shield } from 'lucide-react';

interface LoadingAnimationProps {
  type?: 'default' | 'camera' | 'agent' | 'detection';
  message?: string;
  progress?: number;
}

export function LoadingAnimation({ 
  type = 'default', 
  message = 'Loading...', 
  progress 
}: LoadingAnimationProps) {
  const getIcon = () => {
    switch (type) {
      case 'camera':
        return <Camera className="w-8 h-8 text-blue-400" />;
      case 'agent':
        return <Wifi className="w-8 h-8 text-green-400" />;
      case 'detection':
        return <Shield className="w-8 h-8 text-purple-400" />;
      default:
        return <Loader2 className="w-8 h-8 text-blue-400" />;
    }
  };

  const getAnimation = () => {
    switch (type) {
      case 'camera':
        return 'animate-pulse';
      case 'agent':
        return 'animate-bounce';
      case 'detection':
        return 'animate-spin';
      default:
        return 'animate-spin';
    }
  };

  return (
    <div className="flex flex-col items-center justify-center p-8 space-y-4">
      <div className={`${getAnimation()}`}>
        {getIcon()}
      </div>
      
      <div className="text-center">
        <p className="text-white font-medium">{message}</p>
        
        {progress !== undefined && (
          <div className="mt-3 w-64">
            <div className="bg-gray-700 rounded-full h-2">
              <div 
                className="bg-blue-500 h-2 rounded-full transition-all duration-300"
                style={{ width: `${progress}%` }}
              />
            </div>
            <p className="text-gray-400 text-sm mt-1">{progress}%</p>
          </div>
        )}
      </div>
      
      {/* Animated dots */}
      <div className="flex space-x-1">
        <div className="w-2 h-2 bg-blue-400 rounded-full animate-bounce" style={{ animationDelay: '0ms' }} />
        <div className="w-2 h-2 bg-blue-400 rounded-full animate-bounce" style={{ animationDelay: '150ms' }} />
        <div className="w-2 h-2 bg-blue-400 rounded-full animate-bounce" style={{ animationDelay: '300ms' }} />
      </div>
    </div>
  );
}

export default LoadingAnimation;