/**
 * Camera connection testing utilities
 */

export interface CameraTestResult {
    success: boolean;
    error?: string;
    responseTime?: number;
    statusCode?: number;
}

/**
 * Test if a camera stream URL is accessible
 */
export async function testCameraConnection(streamUrl: string): Promise<CameraTestResult> {
    const startTime = Date.now();

    try {
        console.log(`🔍 Testing camera connection to: ${streamUrl}`);

        // First try a HEAD request to check if the endpoint exists
        try {
            const headResponse = await fetch(streamUrl, {
                method: 'HEAD',
                mode: 'no-cors', // Avoid CORS issues
                signal: AbortSignal.timeout(10000) // 10 second timeout
            });

            const responseTime = Date.now() - startTime;
            console.log(`✅ HEAD request successful, response time: ${responseTime}ms`);

            return {
                success: true,
                responseTime,
                statusCode: headResponse.status
            };
        } catch (headError) {
            console.log(`⚠️ HEAD request failed, trying image load test...`);
        }

        // If HEAD fails, try loading as an image
        return new Promise((resolve) => {
            const img = new Image();
            img.crossOrigin = 'anonymous';

            const timeout = setTimeout(() => {
                resolve({
                    success: false,
                    error: 'Connection timeout after 10 seconds',
                    responseTime: Date.now() - startTime
                });
            }, 10000);

            img.onload = () => {
                clearTimeout(timeout);
                const responseTime = Date.now() - startTime;
                console.log(`✅ Image load successful, response time: ${responseTime}ms`);
                resolve({
                    success: true,
                    responseTime
                });
            };

            img.onerror = (event) => {
                clearTimeout(timeout);
                const responseTime = Date.now() - startTime;
                console.error(`❌ Image load failed:`, event);
                resolve({
                    success: false,
                    error: 'Failed to load camera stream as image',
                    responseTime
                });
            };

            img.src = streamUrl;
        });

    } catch (error) {
        const responseTime = Date.now() - startTime;
        console.error(`❌ Camera test failed:`, error);

        return {
            success: false,
            error: error instanceof Error ? error.message : 'Unknown error',
            responseTime
        };
    }
}

/**
 * Get suggested fixes for common camera connection issues
 */
export function getCameraConnectionSuggestions(streamUrl: string, error?: string): string[] {
    const suggestions: string[] = [];

    // Parse URL to understand the setup
    try {
        const url = new URL(streamUrl);
        const isHttps = url.protocol === 'https:';
        const isLocalNetwork = url.hostname.startsWith('192.168.') ||
            url.hostname.startsWith('10.') ||
            url.hostname.startsWith('172.');

        // HTTPS/HTTP suggestions
        if (isHttps) {
            suggestions.push('🔒 Try using HTTP instead of HTTPS for camera streams');
            suggestions.push(`📝 Test URL: ${streamUrl.replace('https://', 'http://')}`);
        }

        // Network suggestions
        if (!isLocalNetwork) {
            suggestions.push('🌐 Ensure the camera IP is accessible from your network');
            suggestions.push('🔒 Check if the camera requires VPN or network access');
        }

        // Port suggestions
        const port = url.port;
        if (port === '8080') {
            suggestions.push('🔌 Port 8080 is common for HTTP streams');
        } else if (port === '554') {
            suggestions.push('🔌 Port 554 is for RTSP streams - try RTSP URL format');
        }

        // Path suggestions
        if (url.pathname === '/video' || url.pathname === '/video') {
            suggestions.push('📹 Standard MJPEG stream path detected');
        }

        // Error-specific suggestions
        if (error?.includes('CORS')) {
            suggestions.push('🌐 CORS policy blocking access - this is normal for camera streams');
            suggestions.push('✅ Use "Test in Browser" button to verify stream works directly');
        }

        if (error?.includes('timeout')) {
            suggestions.push('⏱️ Connection timeout - check camera is powered on');
            suggestions.push('🔌 Verify network connectivity to the camera');
        }

    } catch (e) {
        suggestions.push('❌ Invalid URL format - check the stream URL');
    }

    // General suggestions
    suggestions.push('🔧 Verify camera is powered on and connected to network');
    suggestions.push('🌐 Test the stream URL directly in a browser');
    suggestions.push('📱 Check camera web interface for correct stream path');

    return suggestions;
}
