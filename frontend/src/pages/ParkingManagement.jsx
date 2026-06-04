import React, { useState, useEffect } from 'react';
import { Card, Select, Button, message, Spin } from 'antd';
import { CarOutlined } from '@ant-design/icons';
import ParkingZoneManager from '../components/ParkingZoneManager';

const ParkingManagement = () => {
  const [cameras, setCameras] = useState([]);
  const [selectedCamera, setSelectedCamera] = useState(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    loadCameras();
  }, []);

  const loadCameras = async () => {
    setLoading(true);
    try {
      const response = await fetch('/api/cameras', {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('token')}`
        }
      });
      
      if (response.ok) {
        const data = await response.json();
        setCameras(data.cameras || []);
      } else {
        message.error('Failed to load cameras');
      }
    } catch (error) {
      message.error('Error loading cameras');
    } finally {
      setLoading(false);
    }
  };

  const startParkingDetection = async (cameraId) => {
    try {
      const response = await fetch(`/api/cameras/${cameraId}/assign-detection`, {
        method: 'PUT',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${localStorage.getItem('token')}`
        },
        body: JSON.stringify({
          detection_type: 'parking-analysis'
        })
      });

      if (response.ok) {
        message.success('Parking detection started');
        loadCameras();
      } else {
        message.error('Failed to start parking detection');
      }
    } catch (error) {
      message.error('Error starting parking detection');
    }
  };

  const stopParkingDetection = async (cameraId) => {
    try {
      const response = await fetch(`/api/cameras/${cameraId}/assign-detection`, {
        method: 'PUT',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${localStorage.getItem('token')}`
        },
        body: JSON.stringify({
          detection_type: 'none'
        })
      });

      if (response.ok) {
        message.success('Parking detection stopped');
        loadCameras();
      } else {
        message.error('Failed to stop parking detection');
      }
    } catch (error) {
      message.error('Error stopping parking detection');
    }
  };

  return (
    <div className="parking-management">
      <Card 
        title={
          <div style={{ display: 'flex', alignItems: 'center' }}>
            <CarOutlined style={{ marginRight: 8 }} />
            Parking Management
          </div>
        }
      >
        <div style={{ marginBottom: 24 }}>
          <h3>Select Camera for Parking Zone Configuration</h3>
          <Select
            placeholder="Select a camera"
            style={{ width: 300, marginRight: 16 }}
            value={selectedCamera}
            onChange={setSelectedCamera}
            loading={loading}
          >
            {cameras.map(camera => (
              <Select.Option key={camera.id} value={camera.id}>
                {camera.name} - {camera.location || 'No location'}
              </Select.Option>
            ))}
          </Select>

          {selectedCamera && (
            <div style={{ marginTop: 16 }}>
              {cameras.find(c => c.id === selectedCamera)?.detection_type === 'parking-analysis' ? (
                <Button 
                  danger
                  onClick={() => stopParkingDetection(selectedCamera)}
                >
                  Stop Parking Detection
                </Button>
              ) : (
                <Button 
                  type="primary"
                  onClick={() => startParkingDetection(selectedCamera)}
                >
                  Start Parking Detection
                </Button>
              )}
            </div>
          )}
        </div>

        {selectedCamera && (
          <ParkingZoneManager
            cameraId={selectedCamera}
            cameraName={cameras.find(c => c.id === selectedCamera)?.name || 'Unknown Camera'}
          />
        )}
      </Card>
    </div>
  );
};

export default ParkingManagement;