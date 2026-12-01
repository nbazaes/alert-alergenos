import React, { createContext, useContext, useEffect, useState } from 'react';
import { api } from '../api/client';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    const token = localStorage.getItem('allerscan_token');
    const alias = localStorage.getItem('allerscan_alias');
    const userId = localStorage.getItem('allerscan_user_id');
    return token && alias ? { token, alias, userId } : null;
  });
  const [profile, setProfile] = useState(null);
  const [catalog, setCatalog] = useState([]);

  const refreshProfile = async () => {
    if (!localStorage.getItem('allerscan_token')) return;
    try {
      const [prof, cat] = await Promise.all([api.getProfile(), api.getCatalog()]);
      setProfile(prof);
      setCatalog(cat);
    } catch (err) {
      if (err.status === 401) {
        logout();
      }
    }
  };

  useEffect(() => {
    if (user) {
      refreshProfile();
    }
  }, [user?.token]);

  const saveSession = (data) => {
    localStorage.setItem('allerscan_token', data.access_token);
    localStorage.setItem('allerscan_alias', data.alias);
    localStorage.setItem('allerscan_user_id', data.user_id);
    setUser({ token: data.access_token, alias: data.alias, userId: data.user_id });
  };

  const login = async (alias, password) => {
    const data = await api.login(alias, password);
    saveSession(data);
    return data;
  };

  const register = async (alias, password) => {
    const data = await api.register(alias, password);
    saveSession(data);
    return data;
  };

  const logout = () => {
    localStorage.removeItem('allerscan_token');
    localStorage.removeItem('allerscan_alias');
    localStorage.removeItem('allerscan_user_id');
    setUser(null);
    setProfile(null);
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        profile,
        setProfile,
        catalog,
        refreshProfile,
        login,
        register,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}
