// Optimized Alert Service for FCM + API Polling Hybrid
class AlertService {
  private lastAlertTimestamp: string | null = null;
  private refreshInterval: NodeJS.Timeout | null = null;
  private onAlertsUpdate: ((alerts: any[]) => void) | null = null;

  constructor() {
    this.lastAlertTimestamp = localStorage.getItem('last_alert_timestamp');
    this.setupFCMListener();
  }

  // Set callback for alert updates
  setOnAlertsUpdate(callback: (alerts: any[]) => void) {
    this.onAlertsUpdate = callback;
  }

  // Setup FCM listener to trigger API refresh
  private setupFCMListener() {
    // Listen for FCM messages
    if ('serviceWorker' in navigator) {
      navigator.serviceWorker.addEventListener('message', (event) => {
        if (event.data?.type === 'FCM_ALERT_RECEIVED') {
          console.log('🔔 FCM alert received, refreshing alerts...');
          this.refreshAlerts();
        }
      });
    }
  }

  // Start periodic refresh (fallback) - reduced frequency
  startPeriodicRefresh(intervalMs: number = 300000) { // 5 minutes instead of 2 minutes
    if (this.refreshInterval) {
      clearInterval(this.refreshInterval);
    }
    
    this.refreshInterval = setInterval(() => {
      this.refreshAlerts();
    }, intervalMs);
  }

  // Stop periodic refresh
  stopPeriodicRefresh() {
    if (this.refreshInterval) {
      clearInterval(this.refreshInterval);
      this.refreshInterval = null;
    }
  }

  // Refresh alerts from API
  async refreshAlerts() {
    try {
      const token = localStorage.getItem('csense_auth_token');
      if (!token) return;

      const params = new URLSearchParams();
      if (this.lastAlertTimestamp) {
        params.append('since', this.lastAlertTimestamp);
      }
      params.append('limit', '50');

      const response = await fetch(`/api/alerts/new?${params}`, {
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        }
      });

      if (response.ok) {
        const data = await response.json();
        
        if (data.alerts && data.alerts.length > 0) {
          console.log(`📱 Received ${data.alerts.length} new alerts`);
          
          // Update timestamp
          this.lastAlertTimestamp = data.server_time;
          if (this.lastAlertTimestamp) {
            localStorage.setItem('last_alert_timestamp', this.lastAlertTimestamp);
          }
          
          // Notify callback
          if (this.onAlertsUpdate) {
            this.onAlertsUpdate(data.alerts);
          }
        }
      }
    } catch (error) {
      console.error('❌ Alert refresh error:', error);
    }
  }

  // Get unread count
  async getUnreadCount(): Promise<number> {
    try {
      const token = localStorage.getItem('csense_auth_token');
      if (!token) return 0;

      const response = await fetch('/api/alerts/count/unread', {
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        }
      });

      if (response.ok) {
        const data = await response.json();
        return data.unread_count || 0;
      }
    } catch (error) {
      console.error('❌ Unread count error:', error);
    }
    return 0;
  }

  // Mark alert as read
  async markAsRead(alertId: string): Promise<boolean> {
    try {
      const token = localStorage.getItem('csense_auth_token');
      if (!token) return false;

      const response = await fetch(`/api/alerts/${alertId}/mark-read`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        }
      });

      return response.ok;
    } catch (error) {
      console.error('❌ Mark as read error:', error);
      return false;
    }
  }

  // Initialize on app focus/resume
  onAppFocus() {
    console.log('📱 App focused, refreshing alerts...');
    this.refreshAlerts();
  }

  // Cleanup
  destroy() {
    this.stopPeriodicRefresh();
    this.onAlertsUpdate = null;
  }
}

export const alertService = new AlertService();
export default AlertService;