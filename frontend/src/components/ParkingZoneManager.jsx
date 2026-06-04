import React, { useState, useEffect } from 'react';
import { Card, List, Button, Modal, message, Tag, Popconfirm } from 'antd';
import { EditOutlined, DeleteOutlined, PlusOutlined } from '@ant-design/icons';
import ZoneSelector from './ZoneSelector';

const ParkingZoneManager = ({ cameraId, cameraName }) => {
  const [zones, setZones] = useState([]);
  const [loading, setLoading] = useState(false);
  const [drawerVisible, setDrawerVisible] = useState(false);
  const [cameraImage, setCameraImage] = useState(null);

  useEffect(() => {
    if (cameraId) {
      loadZones();
      captureFrame();
    }
  }, [cameraId]);

  const loadZones = async () => {
    setLoading(true);
    try {
      const response = await fetch(`/api/parking/zones/${cameraId}`, {
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('token')}`
        }
      });
      
      if (response.ok) {
        const data = await response.json();
        setZones(data.zones || []);
      }
    } catch (error) {
      message.error('Failed to load parking zones');
    } finally {
      setLoading(false);
    }
  };

  const captureFrame = async () => {
    try {
      // Use live stream but ensure it matches detection dimensions
      setCameraImage(`/api/cameras/${cameraId}/live-stream?token=${localStorage.getItem('token')}&width=1280&height=720`);
    } catch (error) {
      console.error('Failed to capture frame:', error);
      // Fallback to basic live stream
      setCameraImage(`/api/cameras/${cameraId}/live-stream?token=${localStorage.getItem('token')}`);
    }
  };

  const deleteZone = async (zoneId) => {
    try {
      const response = await fetch(`/api/parking/zones/${zoneId}`, {
        method: 'DELETE',
        headers: {
          'Authorization': `Bearer ${localStorage.getItem('token')}`
        }
      });
      
      if (response.ok) {
        message.success('Zone deleted successfully');
        loadZones();
      } else {
        message.error('Failed to delete zone');
      }
    } catch (error) {
      message.error('Error deleting zone');
    }
  };

  const getZoneTypeColor = (type) => {
    return type === 'authorized' ? 'green' : 'red';
  };

  return (
    <div className="parking-zone-manager">
      <Card 
        title={`Parking Zones - ${cameraName}`}
        extra={
          <Button 
            type="primary" 
            icon={<PlusOutlined />}
            onClick={() => setDrawerVisible(true)}
          >
            Add Zone
          </Button>
        }
      >
        <List
          loading={loading}
          dataSource={zones}
          renderItem={(zone) => (
            <List.Item
              actions={[
                <Button 
                  icon={<EditOutlined />} 
                  size="small"
                  onClick={() => {
                    // TODO: Implement edit functionality
                    message.info('Edit functionality coming soon');
                  }}
                />,
                <Popconfirm
                  title="Delete this parking zone?"
                  onConfirm={() => deleteZone(zone._id)}
                  okText="Yes"
                  cancelText="No"
                >
                  <Button 
                    icon={<DeleteOutlined />} 
                    size="small" 
                    danger
                  />
                </Popconfirm>
              ]}
            >
              <List.Item.Meta
                title={zone.name}
                description={
                  <div>
                    <Tag color={getZoneTypeColor(zone.zone_type)}>
                      {zone.zone_type === 'authorized' ? 'Authorized Parking' : 'No Parking'}
                    </Tag>
                    <span>Max Vehicles: {zone.max_vehicles}</span>
                    <br />
                    <span style={{ fontSize: 12, color: '#666' }}>
                      Points: {zone.coordinates?.length || 0}
                    </span>
                  </div>
                }
              />
            </List.Item>
          )}
          locale={{ emptyText: 'No parking zones configured' }}
        />
      </Card>

      <Modal
        title="Setup Parking Zones"
        open={drawerVisible}
        onCancel={() => setDrawerVisible(false)}
        footer={null}
        width={1000}
      >
        <ZoneSelector
          cameraId={cameraId}
          zoneType="parking"
          title="Parking Zone Setup"
          description="Draw parking zones for vehicle monitoring and violation detection"
          onSave={() => {
            setDrawerVisible(false);
            loadZones();
          }}
        />
      </Modal>
    </div>
  );
};

export default ParkingZoneManager;