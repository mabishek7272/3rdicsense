// Sound utility functions for notifications

export const playNotificationSound = async (type: 'error' | 'warning' | 'info' | 'success' = 'info') => {
  console.log('🔊 Playing notification sound for type:', type);
  
  try {
    // Try to create audio context
    const audioContext = new (window.AudioContext || (window as any).webkitAudioContext)();
    
    // Resume audio context if suspended (required by some browsers)
    if (audioContext.state === 'suspended') {
      await audioContext.resume();
    }
    
    // Create oscillator for beep sound
    const oscillator = audioContext.createOscillator();
    const gainNode = audioContext.createGain();
    
    // Connect nodes
    oscillator.connect(gainNode);
    gainNode.connect(audioContext.destination);
    
    // Set frequency based on alert type
    let frequency = 800; // Default
    switch (type) {
      case 'error':
        frequency = 1000; // Higher pitch for errors
        break;
      case 'warning':
        frequency = 800; // Medium pitch for warnings
        break;
      case 'success':
        frequency = 600; // Lower pitch for success
        break;
      case 'info':
        frequency = 700; // Info pitch
        break;
    }
    
    // Configure sound
    oscillator.frequency.setValueAtTime(frequency, audioContext.currentTime);
    oscillator.type = 'sine'; // Smooth sine wave
    
    // Configure volume envelope
    gainNode.gain.setValueAtTime(0, audioContext.currentTime);
    gainNode.gain.linearRampToValueAtTime(0.3, audioContext.currentTime + 0.1); // Quick attack
    gainNode.gain.exponentialRampToValueAtTime(0.01, audioContext.currentTime + 0.6); // Fade out
    
    // Play the sound
    oscillator.start(audioContext.currentTime);
    oscillator.stop(audioContext.currentTime + 0.6);
    
    console.log('✅ Notification sound played successfully');
    return true;
  } catch (error) {
    console.error('❌ Failed to play notification sound:', error);
    return false;
  }
};

export const playAlertSequence = async (type: 'error' | 'warning' = 'warning') => {
  console.log('🚨 Playing alert sequence for type:', type);
  
  try {
    // Play multiple beeps for critical alerts
    if (type === 'error') {
      await playNotificationSound('error');
      await new Promise(resolve => setTimeout(resolve, 200));
      await playNotificationSound('error');
      await new Promise(resolve => setTimeout(resolve, 200));
      await playNotificationSound('error');
    } else {
      await playNotificationSound('warning');
    }
    
    console.log('✅ Alert sequence completed');
    return true;
  } catch (error) {
    console.error('❌ Failed to play alert sequence:', error);
    return false;
  }
};