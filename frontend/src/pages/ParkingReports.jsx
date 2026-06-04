import React, { useState, useEffect } from 'react';
import { Card, Select, DatePicker, Button, Table, message, Tag } from 'antd';
import { DownloadOutlined, FileTextOutlined } from '@ant-design/icons';
import moment from 'moment';

const { RangePicker } = DatePicker;

const ParkingReports = () => {
  const [cameras, setCameras] = useState([]);
  const [selectedCamera, setSelectedCamera] = useState(null);
  const [dateRange, setDateRange] = useState([moment().subtract(7, 'days'), moment()]);
  const [reportData, setReportData] = useState(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    loadCameras();
  }, []);

  const loadCameras = async () => {
    try {
      const response = await fetch('/api/cameras', {
        headers: { 'Authorization': `Bearer ${localStorage.getItem('token')}` }
      });
      if (response.ok) {
        const data = await response.json();
        const parkingCameras = data.cameras.filter(c => c.detection_type === 'parking-analysis');
        setCameras(parkingCameras);
      }
    } catch (error) {
      message.error('Failed to load cameras');
    }
  };

  const generateReport = async (format = 'json') => {
    if (!selectedCamera || !dateRange) {
      message.error('Please select camera and date range');
      return;
    }

    setLoading(true);
    try {
      const [startDate, endDate] = dateRange;
      const response = await fetch(
        `/api/parking/reports/${selectedCamera}?start_date=${startDate.format('YYYY-MM-DD')}&end_date=${endDate.format('YYYY-MM-DD')}&format=${format}`,
        {
          headers: { 'Authorization': `Bearer ${localStorage.getItem('token')}` }
        }
      );

      if (response.ok) {
        if (format === 'csv') {
          const blob = await response.blob();
          const url = window.URL.createObjectURL(blob);
          const a = document.createElement('a');
          a.href = url;
          a.download = `parking_report_${selectedCamera}_${startDate.format('YYYY-MM-DD')}_${endDate.format('YYYY-MM-DD')}.csv`;
          a.click();
          message.success('CSV report downloaded');
        } else {
          const data = await response.json();
          setReportData(data);
          message.success('Report generated successfully');
        }
      } else {
        message.error('Failed to generate report');
      }
    } catch (error) {
      message.error('Error generating report');
    } finally {
      setLoading(false);
    }
  };

  const columns = [
    {
      title: 'Time',
      dataIndex: 'timestamp',
      key: 'timestamp',
      render: (timestamp) => moment(timestamp).format('YYYY-MM-DD HH:mm:ss')
    },
    {
      title: 'Event',
      dataIndex: 'event_type',
      key: 'event_type',
      render: (type) => {
        const colors = {
          'vehicle_parked': 'green',
          'vehicle_left': 'blue',
          'parking_violation': 'red'
        };
        return <Tag color={colors[type] || 'default'}>{type}</Tag>;
      }
    },
    {
      title: 'Vehicle ID',
      dataIndex: 'vehicle_id',
      key: 'vehicle_id'
    },
    {
      title: 'Duration (min)',
      dataIndex: 'duration_minutes',
      key: 'duration_minutes'
    },
    {
      title: 'Zone',
      dataIndex: 'zone_id',
      key: 'zone_id'
    }
  ];

  return (
    <div className="parking-reports">
      <Card title={<><FileTextOutlined /> Parking Reports</>}>
        <div style={{ marginBottom: 24 }}>
          <div style={{ display: 'flex', gap: 16, marginBottom: 16 }}>
            <Select
              placeholder="Select Camera"
              style={{ width: 300 }}
              value={selectedCamera}
              onChange={setSelectedCamera}
            >
              {cameras.map(camera => (
                <Select.Option key={camera.id} value={camera.id}>
                  {camera.name}
                </Select.Option>
              ))}
            </Select>

            <RangePicker
              value={dateRange}
              onChange={setDateRange}
              format="YYYY-MM-DD"
            />

            <Button 
              type="primary" 
              onClick={() => generateReport('json')}
              loading={loading}
            >
              Generate Report
            </Button>

            <Button 
              icon={<DownloadOutlined />}
              onClick={() => generateReport('csv')}
              loading={loading}
            >
              Download CSV
            </Button>
          </div>
        </div>

        {reportData && (
          <>
            <div style={{ marginBottom: 24 }}>
              <Card size="small" title="Summary">
                <div style={{ display: 'flex', gap: 32 }}>
                  <div>
                    <strong>Total Vehicles:</strong> {reportData.summary.total_vehicles}
                  </div>
                  <div>
                    <strong>Violations:</strong> {reportData.summary.violations}
                  </div>
                  <div>
                    <strong>Avg Duration:</strong> {reportData.summary.avg_duration_minutes} min
                  </div>
                </div>
              </Card>
            </div>

            <Table
              columns={columns}
              dataSource={reportData.events}
              rowKey="_id"
              pagination={{ pageSize: 20 }}
              scroll={{ x: 800 }}
            />
          </>
        )}
      </Card>
    </div>
  );
};

export default ParkingReports;