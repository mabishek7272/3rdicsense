// Mock data for when backend is not available
export const mockCameras = [
  {
    _id: "mock-cam-1",
    name: "Front Entrance",
    rtsp_url: "rtsp://demo:demo@ipvmdemo.dyndns.org:5541/onvif-media/media.amp",
    location: "Main Entrance",
    detection_type: "fall-detection",
    status: "online"
  },
  {
    _id: "mock-cam-2", 
    name: "Parking Area",
    rtsp_url: "rtsp://demo:demo@ipvmdemo.dyndns.org:5542/onvif-media/media.amp",
    location: "Parking Lot",
    detection_type: "anpr",
    status: "online"
  }
];

export const mockAlerts = [
  {
    id: "alert-1",
    type: "fall-detection",
    message: "Fall detected in Front Entrance",
    timestamp: new Date().toISOString(),
    camera: "Front Entrance",
    confidence: 0.95,
    priority: "high"
  },
  {
    id: "alert-2",
    type: "anpr",
    message: "Vehicle detected: ABC123",
    timestamp: new Date(Date.now() - 300000).toISOString(),
    camera: "Parking Area", 
    confidence: 0.87,
    priority: "medium"
  }
];

export const mockStats = {
  total_cameras: 2,
  active_detections: 2,
  alerts_sent_today: 5,
  total_alerts: 23,
  cpu_usage: 45,
  memory_usage: 68,
  uptime: "99.8%"
};