import { useState, useEffect } from 'react';
import { authAPI, setAuthToken, removeAuthToken } from '@/services/api';
import { User, LoginRequest } from '@/types';

interface AuthState {
  user: User | null;
  isLoading: boolean;
  isAuthenticated: boolean;
}

export const useAuth = () => {
  const [authState, setAuthState] = useState<AuthState>({
    user: null,
    isLoading: true,
    isAuthenticated: false,
  });

  useEffect(() => {
    const token = localStorage.getItem('authToken');
    if (token) {
      setAuthToken(token);
      loadCurrentUser();
    } else {
      setAuthState((prev: AuthState) => ({ ...prev, isLoading: false }));
    }
  }, []);

  const loadCurrentUser = async () => {
    try {
      const user = await authAPI.getCurrentUser();
      setAuthState({
        user,
        isLoading: false,
        isAuthenticated: true,
      });
    } catch (error) {
      console.error('Failed to load current user:', error);
      removeAuthToken();
      setAuthState({
        user: null,
        isLoading: false,
        isAuthenticated: false,
      });
    }
  };

  const login = async (credentials: LoginRequest) => {
    try {
      setAuthState((prev: AuthState) => ({ ...prev, isLoading: true }));
      
      const tokenData = await authAPI.login(credentials);
      setAuthToken(tokenData.access_token);
      
      const user = await authAPI.getCurrentUser();
      setAuthState({
        user,
        isLoading: false,
        isAuthenticated: true,
      });
      
      return { success: true };
    } catch (error: any) {
      setAuthState({
        user: null,
        isLoading: false,
        isAuthenticated: false,
      });
      
      return {
        success: false,
        error: error.response?.data?.detail || 'Login failed',
      };
    }
  };

  const logout = () => {
    // Clear the token from localStorage and API client
    removeAuthToken();
    localStorage.removeItem('authToken');
    
    // Reset auth state
    setAuthState({
      user: null,
      isLoading: false,
      isAuthenticated: false,
    });
  };

  return {
    ...authState,
    login,
    logout,
  };
};
