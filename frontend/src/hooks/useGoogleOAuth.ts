// Google OAuth hook removed - using email/password authentication only

export const useGoogleOAuth = () => {
  return {
    renderGoogleButton: () => {},
    signInWithGoogle: () => {},
    signInWithGooglePopup: () => {},
  };
};