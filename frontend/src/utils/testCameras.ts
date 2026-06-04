// Camera utility functions
import { Camera } from '../types/camera';

// Function to get current cameras
export const getCurrentCameras = (): Camera[] => {
    const savedCameras = localStorage.getItem('csense-cameras');
    return savedCameras ? JSON.parse(savedCameras) : [];
};

// Function to save cameras
export const saveCameras = (cameras: Camera[]) => {
    localStorage.setItem('csense-cameras', JSON.stringify(cameras));
};
