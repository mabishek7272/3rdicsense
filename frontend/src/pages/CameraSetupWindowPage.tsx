import React from 'react';
import { useSearchParams } from 'react-router-dom';
// import CameraSetupWindow from '../components/CameraSetupWindow';

const CameraSetupWindowPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  
  const props = {
    deviceType: searchParams.get('deviceType') as 'nvr' | 'dvr' || 'dvr',
    brand: searchParams.get('brand') || 'hikvision',
    ip: searchParams.get('ip') || '',
    username: searchParams.get('username') || '',
    password: searchParams.get('password') || '',
    port: searchParams.get('port') || '80',
    rtspPort: searchParams.get('rtspPort') || '554'
  };

  return <div>Camera Setup Window - Component not available</div>;
};

export default CameraSetupWindowPage;
