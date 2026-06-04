export type DetectionType = 'fall-detection' | 'anpr' | 'fire-smoke';

export interface Camera {
  id: string;
  name: string;
  streamUrl: string;
  detectionType: DetectionType;
  detectionActive?: boolean;
  location?: string;
  status?: 'online' | 'offline' | 'error';
  ip?: string;
  port?: number;
  username?: string;
  password?: string;
  // Add missing properties for compatibility
  isRecording?: boolean;
  hasAudio?: boolean;
  audioEnabled?: boolean;
  resolution?: string;
  fps?: number;
  alerts?: Alert[];
}

export interface Alert {
  id: string;
  cameraId: string;
  type: DetectionType;
  message: string;
  confidence: number;
  timestamp: Date;
  imageUrl?: string;
  metadata?: Record<string, any>;
  active: boolean;
}

export interface DetectionService {
  type: DetectionType;
  name: string;
  description: string;
  port: number;
  icon: string;
  color: string;
}