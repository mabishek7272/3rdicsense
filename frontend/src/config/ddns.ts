/**
 * DDNS Configuration for Frontend
 * Centralized configuration for dns.csense.airivu.in integration
 */

export const DDNS_CONFIG = {
  serverUrl: 'https://dns.csense.airivu.in',
  domainSuffix: '.csense',
  updateInterval: 300000, // 5 minutes in milliseconds
  timeout: 10000, // 10 seconds
  hostnameFormat: 'cam-{ip-with-dashes}-{timestamp}'
};

export const CAMERA_BRANDS = {
  hikvision: {
    name: 'Hikvision',
    color: 'bg-blue-500',
    defaultPorts: [80, 8080, 554],
    rtspPaths: [
      '/Streaming/Channels/101',
      '/Streaming/Channels/102'
    ]
  },
  dahua: {
    name: 'Dahua',
    color: 'bg-green-500',
    defaultPorts: [80, 37777, 554],
    rtspPaths: [
      '/cam/realmonitor?channel=1&subtype=0',
      '/cam/realmonitor?channel=1&subtype=1'
    ]
  },
  axis: {
    name: 'Axis',
    color: 'bg-purple-500',
    defaultPorts: [80, 554],
    rtspPaths: [
      '/axis-media/media.amp'
    ]
  },
  generic: {
    name: 'Generic',
    color: 'bg-gray-500',
    defaultPorts: [80, 554, 8080],
    rtspPaths: [
      '/stream1',
      '/stream2'
    ]
  }
};

export const DEFAULT_CREDENTIALS = {
  username: 'admin',
  password: 'admin123'
};

export interface DDNSCamera {
  hostname: string;
  ip: string;
  brand: string;
  model: string;
  rtsp_urls: string[];
  ddns_rtsp_urls: string[];
  last_update?: string;
  age_hours?: number;
  update_count?: number;
}

export interface CameraDiscoveryConfig {
  networkRange: string;
  scanPorts: number[];
  timeout: number;
  autoRegisterDDNS: boolean;
}

export const DEFAULT_DISCOVERY_CONFIG: CameraDiscoveryConfig = {
  networkRange: '192.168.1.0/24',
  scanPorts: [80, 554, 8080, 8000, 37777, 34567],
  timeout: 3,
  autoRegisterDDNS: true
};

/**
 * Generate DDNS hostname for camera
 */
export function generateCameraHostname(ip: string, timestamp?: number): string {
  const ts = timestamp || Math.floor(Date.now() / 1000);
  const ipWithDashes = ip.replace(/\./g, '-');
  return `cam-${ipWithDashes}-${ts}`;
}

/**
 * Generate RTSP URLs for camera with DDNS hostname
 */
export function generateRTSPUrls(
  brand: string,
  hostname: string,
  username: string = DEFAULT_CREDENTIALS.username,
  password: string = DEFAULT_CREDENTIALS.password
): string[] {
  const brandConfig = CAMERA_BRANDS[brand.toLowerCase() as keyof typeof CAMERA_BRANDS] || CAMERA_BRANDS.generic;
  const fullHostname = `${hostname}${DDNS_CONFIG.domainSuffix}`;
  
  return brandConfig.rtspPaths.map(path => 
    `rtsp://${username}:${password}@${fullHostname}:554${path}`
  );
}

/**
 * Get brand configuration
 */
export function getBrandConfig(brand: string) {
  return CAMERA_BRANDS[brand.toLowerCase() as keyof typeof CAMERA_BRANDS] || CAMERA_BRANDS.generic;
}

/**
 * Format camera age for display
 */
export function formatCameraAge(ageHours: number): string {
  if (ageHours < 1) {
    return `${Math.round(ageHours * 60)}m ago`;
  } else if (ageHours < 24) {
    return `${Math.round(ageHours)}h ago`;
  } else {
    return `${Math.round(ageHours / 24)}d ago`;
  }
}

/**
 * Get status color based on camera age
 */
export function getStatusColor(ageHours: number): string {
  if (ageHours < 1) return 'text-green-400';
  if (ageHours < 24) return 'text-yellow-400';
  return 'text-red-400';
}

/**
 * Validate DDNS service connectivity
 */
export async function validateDDNSService(): Promise<{
  valid: boolean;
  serverUrl: string;
  error?: string;
  responseTime?: number;
}> {
  try {
    const startTime = Date.now();
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), DDNS_CONFIG.timeout);
    
    const response = await fetch(`${DDNS_CONFIG.serverUrl}/health`, {
      method: 'GET',
      signal: controller.signal
    });
    
    clearTimeout(timeoutId);
    
    const responseTime = Date.now() - startTime;
    
    return {
      valid: response.ok,
      serverUrl: DDNS_CONFIG.serverUrl,
      responseTime
    };
  } catch (error) {
    return {
      valid: false,
      serverUrl: DDNS_CONFIG.serverUrl,
      error: error instanceof Error ? error.message : 'Unknown error'
    };
  }
}