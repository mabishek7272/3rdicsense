import { useState, useEffect } from 'react';
import { WelcomeScreen } from './components/WelcomeScreen';
import { CSENSELayoutWithNotifications } from './components/CSENSELayoutWithNotifications';
import { Dashboard } from './components/Dashboard';
import { LiveCameras } from './components/LiveCameras';
import { History } from './components/History';
import { Alerts } from './components/Alerts';
import { Settings } from './components/Settings';
import { Profile } from './components/Profile';
import { Auth } from './components/Auth';
// import { CameraSystemSetup } from './components/CameraSystemSetup';
import { LiveMonitoring } from './components/LiveMonitoring';
import { Support } from './components/Support';
import { Pricing } from './components/Pricing';
import { useNotifications } from './hooks/useNotifications';
import { isAuthenticated as checkAuthStatus, authAPI, clearAuthToken } from './services/api';

export default function AppWithNotifications() {
    const [currentView, setCurrentView] = useState<'welcome' | 'auth' | 'setup' | 'monitoring' | 'app' | 'support' | 'pricing'>('welcome');
    const [activeTab, setActiveTab] = useState('dashboard');
    const [isAuthenticated, setIsAuthenticated] = useState(false);
    const [user, setUser] = useState<any>(null);
    const [setupData, setSetupData] = useState<any>(null);
    const [systemAlerts, setSystemAlerts] = useState<any[]>([]);
    const [detectionActive, setDetectionActive] = useState(false);
    const [backendUrl] = useState('');
    const [alertsInitialFilter, setAlertsInitialFilter] = useState('all');
    const [authLoading, setAuthLoading] = useState(true);

    // Check for existing authentication on app load
    useEffect(() => {
        const checkExistingAuth = async () => {
            try {
                if (checkAuthStatus()) {
                    const currentUser = await authAPI.getCurrentUser();
                    setUser({
                        email: currentUser.email,
                        name: `${currentUser.first_name} ${currentUser.last_name}`,
                        firstName: currentUser.first_name,
                        lastName: currentUser.last_name,
                        phone: currentUser.phone,
                        isExistingUser: true,
                        provider: currentUser.provider
                    });
                    setIsAuthenticated(true);
                    setCurrentView('app'); // Skip setup for now, go directly to app
                }
            } catch (error) {
                console.error('Authentication check failed:', error);
                clearAuthToken();
            } finally {
                setAuthLoading(false);
            }
        };

        checkExistingAuth();
    }, []);

    // Reset alerts filter when leaving alerts tab
    useEffect(() => {
        if (activeTab !== 'alerts') {
            setAlertsInitialFilter('all');
        }
    }, [activeTab]);
    const {
        notifications,
        unreadCount,
        addNotification,
        markAsRead,
        markAllAsRead,
        deleteNotification
    } = useNotifications();

    // Simulate real-time notifications
    useEffect(() => {
        if (!isAuthenticated) return;

        const interval = setInterval(() => {
            // Randomly add notifications (for demo purposes)
            const shouldAddNotification = Math.random() < 0.1; // 10% chance every 30 seconds

            if (shouldAddNotification) {
                const notificationTypes = [
                    {
                        type: 'alert' as const,
                        title: 'Motion Detected',
                        message: `Unusual activity detected in Camera ${Math.floor(Math.random() * 5) + 1}`,
                        priority: 'high' as const
                    },
                    {
                        type: 'warning' as const,
                        title: 'Camera Offline',
                        message: `Camera ${Math.floor(Math.random() * 5) + 1} has lost connection`,
                        priority: 'medium' as const
                    },
                    {
                        type: 'info' as const,
                        title: 'Recording Started',
                        message: `Scheduled recording has started for Camera ${Math.floor(Math.random() * 5) + 1}`,
                        priority: 'low' as const
                    },
                    {
                        type: 'success' as const,
                        title: 'System Update',
                        message: 'Detection model updated successfully',
                        priority: 'low' as const
                    }
                ];

                const randomNotification = notificationTypes[Math.floor(Math.random() * notificationTypes.length)];
                addNotification({
                    ...randomNotification,
                    read: false
                });
            }
        }, 30000); // Check every 30 seconds

        return () => clearInterval(interval);
    }, [isAuthenticated, addNotification]);

    const handleAuthSuccess = (userData: any, setup?: any) => {
        console.log('Auth successful:', userData);
        setUser(userData.user || userData); // Handle both old and new format
        setIsAuthenticated(true);

        if (setup) {
            setSetupData(setup);
            setCurrentView('app');
        } else {
            setCurrentView('setup');
        }
    };

    const handleSetupComplete = (setup: any) => {
        console.log('Setup completed:', setup);
        setSetupData(setup);
        setCurrentView('app');
    };

    const startDetection = (cameraIp: string, cameraId: string): Promise<any> => {
        setDetectionActive(true);
        console.log('Detection started for camera:', cameraIp, cameraId);

        // Add notification when detection starts
        addNotification({
            type: 'success',
            title: 'Detection Started',
            message: `AI detection system is now active for Camera ${cameraId}`,
            read: false,
            priority: 'medium'
        });

        return Promise.resolve();
    };

    const stopDetection = (): Promise<any> => {
        setDetectionActive(false);
        console.log('Detection stopped');

        // Add notification when detection stops
        addNotification({
            type: 'info',
            title: 'Detection Stopped',
            message: 'AI detection system has been deactivated',
            read: false,
            priority: 'low'
        });

        return Promise.resolve();
    };

    const fetchDetectionStats = () => {
        return Promise.resolve({
            totalDetections: Math.floor(Math.random() * 100),
            fallDetections: Math.floor(Math.random() * 20),
            fireDetections: Math.floor(Math.random() * 5),
            anprDetections: Math.floor(Math.random() * 50)
        });
    };

    const fetchActiveStreams = () => {
        return Promise.resolve([]);
    };

    const handleShowAuth = () => {
        console.log('Show auth');
        setCurrentView('auth');
    };

    const handleShowSupport = () => {
        console.log('Show support modal');
        setCurrentView('support');
    };

    const handleCloseSupport = () => {
        console.log('Close support modal');
        if (isAuthenticated) {
            setCurrentView('app');
        } else {
            setCurrentView('welcome');
        }
    };

    const handleLogout = () => {
        console.log('Logout triggered');
        clearAuthToken(); // Clear the stored token
        setIsAuthenticated(false);
        setUser(null);
        setSetupData(null);
        setSystemAlerts([]);
        setActiveTab('dashboard');
        setCurrentView('welcome');
    };

    const handleTabChange = (tab: string) => {
        console.log('Tab change requested:', tab);

        if (tab === 'support') {
            handleShowSupport();
            return;
        }

        const validTabs = ['dashboard', 'cameras', 'history', 'alerts', 'settings', 'profile'];
        if (validTabs.includes(tab)) {
            setActiveTab(tab);
        } else {
            console.warn('Invalid tab requested:', tab);
        }
    };

    const addDynamicAlert = (alert: any) => {
        console.log('Adding dynamic alert:', alert);
        setSystemAlerts(prev => [alert, ...prev]);

        // Also add as notification
        addNotification({
            type: 'alert',
            title: alert.type || 'New Alert',
            message: alert.message || 'A new alert has been generated',
            read: false,
            priority: alert.severity || 'medium'
        });
    };

    const renderContent = () => {
        console.log('Rendering content for tab:', activeTab);

        switch (activeTab) {
            case 'dashboard':
                return <Dashboard setupData={setupData} onAddAlert={addDynamicAlert} backendUrl={backendUrl} detectionActive={detectionActive} fetchDetectionStats={fetchDetectionStats} fetchActiveStreams={fetchActiveStreams} onNavigateToTab={handleTabChange} />;
            case 'cameras':
                return <LiveCameras setupData={setupData} onAddAlert={addDynamicAlert} startDetection={startDetection} stopDetection={stopDetection} detectionActive={detectionActive} />;
            case 'history':
                return <History onAddAlert={addDynamicAlert} />;
            case 'alerts':
                return <Alerts systemAlerts={systemAlerts} onUpdateAlerts={setSystemAlerts} initialFilter={alertsInitialFilter} />;
            case 'settings':
                return <Settings setupData={setupData} />;
            case 'profile':
                return <Profile onNavigateToTab={handleTabChange} onAddAlert={addDynamicAlert} />;
            default:
                console.warn('Unknown tab, defaulting to dashboard:', activeTab);
                return <Dashboard setupData={setupData} onAddAlert={addDynamicAlert} backendUrl={backendUrl} detectionActive={detectionActive} fetchDetectionStats={fetchDetectionStats} fetchActiveStreams={fetchActiveStreams} onNavigateToTab={handleTabChange} />;
        }
    };

    const totalAlertCount = systemAlerts.filter(alert => !alert.read).length;

    console.log('App state:', {
        currentView,
        activeTab,
        isAuthenticated,
        user: user ? { email: user.email, name: user.name } : null,
        alertCount: totalAlertCount,
        notificationCount: unreadCount,
        isDemoMode: setupData?.isDemoMode || false,
        authLoading
    });

    // Show loading state while checking authentication
    if (authLoading) {
        return (
            <div className="min-h-screen bg-gray-950 flex items-center justify-center">
                <div className="text-center">
                    <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600 mx-auto mb-4"></div>
                    <p className="text-gray-400">Loading...</p>
                </div>
            </div>
        );
    }

    if (currentView === 'welcome') {
        return (
            <WelcomeScreen
                onShowAuth={handleShowAuth}
                onShowSupport={handleShowSupport}
            />
        );
    }

    if (currentView === 'pricing') {
        return (
            <Pricing />
        );
    }

    if (currentView === 'auth') {
        return (
            <Auth
                onAuthSuccess={handleAuthSuccess}
                onBack={() => setCurrentView('welcome')}
            />
        );
    }

    if (currentView === 'setup' && user) {
        // Skip setup for now, go directly to app
        setCurrentView('app');
        return null;
    }

    if (currentView === 'monitoring' && setupData) {
        return (
            <LiveMonitoring
                setupData={setupData}
                onBackToSetup={() => setCurrentView('setup')}
            />
        );
    }

    const handleNavigateToAlerts = () => {
        setAlertsInitialFilter('critical');
        setActiveTab('alerts');
    };

    return (
        <div className="min-h-screen bg-gray-950">
            <CSENSELayoutWithNotifications
                activeTab={activeTab}
                onTabChange={handleTabChange}
                isAuthenticated={isAuthenticated}
                user={user}
                onShowAuth={handleShowAuth}
                onShowSupport={handleShowSupport}
                onLogout={handleLogout}
                alertCount={totalAlertCount}
                notifications={notifications}
                onMarkNotificationAsRead={markAsRead}
                onMarkAllNotificationsAsRead={markAllAsRead}
                onDeleteNotification={deleteNotification}
                onNavigateToAlerts={handleNavigateToAlerts}
            >
                {renderContent()}
            </CSENSELayoutWithNotifications>

            {currentView === 'support' && (
                <Support onClose={handleCloseSupport} />
            )}
        </div>
    );
}
