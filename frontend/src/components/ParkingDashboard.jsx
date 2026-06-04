import React, { useState, useEffect } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from './ui/card';
import { Badge } from './ui/badge';
import { Progress } from './ui/progress';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from './ui/select';
import { Car, AlertTriangle, Clock, TrendingUp } from 'lucide-react';
import { ChartContainer, ChartTooltip, ChartTooltipContent } from './ui/chart';
import { LineChart, Line, XAxis, YAxis, ResponsiveContainer } from 'recharts';

const ParkingDashboard = () => {
  const [cameras, setCameras] = useState([]);
  const [selectedCamera, setSelectedCamera] = useState(null);
  const [analytics, setAnalytics] = useState(null);
  const [occupancy, setOccupancy] = useState([]);
  const [violations, setViolations] = useState([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    loadCameras();
  }, []);

  useEffect(() => {
    if (selectedCamera) {
      loadAnalytics();
      loadOccupancy();
      loadViolations();
      
      // Auto-refresh only when page is visible and reduce frequency
      const interval = setInterval(() => {
        if (!document.hidden) {
          loadOccupancy();
          loadViolations();
        }
      }, 120000); // Refresh every 2 minutes instead of 30 seconds
      
      return () => clearInterval(interval);
    }
  }, [selectedCamera]);

  const loadCameras = async () => {
    try {
      const response = await fetch('/api/cameras', {
        headers: { 'Authorization': `Bearer ${localStorage.getItem('csense_auth_token')}` }
      });
      if (response.ok) {
        const data = await response.json();
        // Use all cameras instead of filtering by detection_type
        const parkingCameras = data.cameras || [];
        const allCamerasOption = { _id: 'all', name: 'All Cameras (Aggregated)' };
        setCameras([allCamerasOption, ...parkingCameras]);
        if (parkingCameras.length > 0) {
          setSelectedCamera('all');
        }
      }
    } catch (error) {
      console.error('Failed to load cameras:', error);
    }
  };

  const loadAnalytics = async () => {
    setLoading(true);
    try {
      const endpoint = selectedCamera === 'all' 
        ? '/api/parking/analytics/all'
        : `/api/parking/analytics/${selectedCamera}`;
      
      const response = await fetch(endpoint, {
        headers: { 'Authorization': `Bearer ${localStorage.getItem('csense_auth_token')}` }
      });
      
      if (response.ok) {
        const data = await response.json();
        setAnalytics(data);
      } else if (response.status === 404) {
        // Handle missing parking analytics gracefully
        setAnalytics({
          total_vehicles: 0,
          current_parked: 0,
          violations: 0,
          peak_occupancy: 0,
          hourly_data: Array(24).fill(0)
        });
      }
    } catch (error) {
      console.error('Failed to load analytics:', error);
      // Set default analytics on error
      setAnalytics({
        total_vehicles: 0,
        current_parked: 0,
        violations: 0,
        peak_occupancy: 0,
        hourly_data: Array(24).fill(0)
      });
    } finally {
      setLoading(false);
    }
  };

  const loadOccupancy = async () => {
    try {
      const endpoint = selectedCamera === 'all'
        ? '/api/parking/occupancy/all'
        : `/api/parking/occupancy/${selectedCamera}`;
        
      const response = await fetch(endpoint, {
        headers: { 'Authorization': `Bearer ${localStorage.getItem('csense_auth_token')}` }
      });
      if (response.ok) {
        const data = await response.json();
        setOccupancy(data.zones || []);
      } else if (response.status === 404) {
        setOccupancy([]);
      }
    } catch (error) {
      console.error('Failed to load occupancy:', error);
      setOccupancy([]);
    }
  };

  const loadViolations = async () => {
    try {
      const endpoint = selectedCamera === 'all'
        ? '/api/parking/violations/all'
        : `/api/parking/violations/${selectedCamera}`;
        
      const response = await fetch(endpoint, {
        headers: { 'Authorization': `Bearer ${localStorage.getItem('csense_auth_token')}` }
      });
      if (response.ok) {
        const data = await response.json();
        setViolations(data.violations || []);
      } else if (response.status === 404) {
        setViolations([]);
      }
    } catch (error) {
      console.error('Failed to load violations:', error);
      setViolations([]);
    }
  };

  const hourlyChartData = analytics ? analytics.hourly_data.map((count, hour) => ({
    hour: `${hour}:00`,
    vehicles: count
  })) : [];

  const chartConfig = {
    data: hourlyChartData,
    xField: 'hour',
    yField: 'vehicles',
    point: { size: 5, shape: 'diamond' },
    smooth: true,
  };

  return (
    <div className="parking-dashboard space-y-6">
      <div className="mb-6">
        <Select value={selectedCamera} onValueChange={setSelectedCamera}>
          <SelectTrigger className="w-[300px]">
            <SelectValue placeholder="Select Camera" />
          </SelectTrigger>
          <SelectContent>
            {cameras.map(camera => (
              <SelectItem key={camera._id} value={camera._id}>
                {camera.name}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      {analytics && (
        <>
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-6">
            <Card>
              <CardContent className="p-6">
                <div className="flex items-center space-x-2">
                  <Car className="h-4 w-4 text-blue-500" />
                  <div>
                    <p className="text-sm font-medium text-gray-600">Total Vehicles Today</p>
                    <p className="text-2xl font-bold">{analytics.total_vehicles}</p>
                  </div>
                </div>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-6">
                <div className="flex items-center space-x-2">
                  <Clock className="h-4 w-4 text-green-500" />
                  <div>
                    <p className="text-sm font-medium text-gray-600">Current Parked</p>
                    <p className="text-2xl font-bold">{analytics.current_parked}</p>
                  </div>
                </div>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-6">
                <div className="flex items-center space-x-2">
                  <AlertTriangle className="h-4 w-4 text-red-500" />
                  <div>
                    <p className="text-sm font-medium text-gray-600">Violations</p>
                    <p className="text-2xl font-bold text-red-600">{analytics.violations}</p>
                  </div>
                </div>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="p-6">
                <div className="flex items-center space-x-2">
                  <TrendingUp className="h-4 w-4 text-purple-500" />
                  <div>
                    <p className="text-sm font-medium text-gray-600">Peak Occupancy</p>
                    <p className="text-2xl font-bold">{analytics.peak_occupancy} vehicles</p>
                  </div>
                </div>
              </CardContent>
            </Card>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-6">
            <div className="lg:col-span-2">
              <Card>
                <CardHeader>
                  <CardTitle>Hourly Vehicle Activity</CardTitle>
                </CardHeader>
                <CardContent>
                  <ChartContainer config={{ vehicles: { label: 'Vehicles', color: '#3b82f6' } }} className="h-[300px]">
                    <LineChart data={hourlyChartData}>
                      <XAxis dataKey="hour" />
                      <YAxis />
                      <ChartTooltip content={<ChartTooltipContent />} />
                      <Line type="monotone" dataKey="vehicles" stroke="#3b82f6" strokeWidth={2} />
                    </LineChart>
                  </ChartContainer>
                </CardContent>
              </Card>
            </div>
            <div>
              <Card>
                <CardHeader>
                  <CardTitle>Zone Occupancy</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="space-y-4">
                    {occupancy.map((zone, index) => (
                      <div key={index} className="space-y-2">
                        <div className="flex justify-between items-center">
                          <span className="text-sm font-medium">{zone.name}</span>
                          <Badge variant={zone.zone_type === 'authorized' ? 'default' : 'destructive'}>
                            {zone.current_vehicles}/{zone.max_vehicles}
                          </Badge>
                        </div>
                        <Progress 
                          value={zone.occupancy_rate} 
                          className={`h-2 ${zone.occupancy_rate > 80 ? 'bg-red-100' : 'bg-gray-100'}`}
                        />
                      </div>
                    ))}
                  </div>
                </CardContent>
              </Card>
            </div>
          </div>

          <Card>
            <CardHeader>
              <CardTitle>Recent Violations</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                {violations.map((violation, index) => (
                  <div key={index} className="flex items-center justify-between p-3 border rounded-lg">
                    <div className="flex-1">
                      <p className="font-medium">Vehicle {violation.vehicle_id}</p>
                      <p className="text-sm text-gray-600">{violation.message}</p>
                      <p className="text-xs text-gray-400">
                        {new Date(violation.timestamp).toLocaleString()}
                      </p>
                    </div>
                    <Badge variant="destructive">Violation</Badge>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        </>
      )}
      
      {loading && (
        <div className="flex items-center justify-center p-8">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500"></div>
          <span className="ml-2">Loading parking data...</span>
        </div>
      )}
    </div>
  );
};

export default ParkingDashboard;