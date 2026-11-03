import { createContext, useContext, useEffect, useState } from "react";
import apiClient from "../api/client";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const restoreSession = async () => {
      const token = localStorage.getItem("access_token");
      if (!token) { setLoading(false); return; }
      try {
        const response = await apiClient.get("/auth/me");
        setUser(response.data);
        localStorage.setItem("current_user", JSON.stringify(response.data));
      } catch {
        localStorage.removeItem("access_token");
        localStorage.removeItem("current_user");
      } finally {
        setLoading(false);
      }
    };
    restoreSession();
  }, []);

  const login = async (email, password) => {
    const tokenResponse = await apiClient.post("/auth/login", { email, password });
    localStorage.setItem("access_token", tokenResponse.data.access_token);
    const userResponse = await apiClient.get("/auth/me");
    localStorage.setItem("current_user", JSON.stringify(userResponse.data));
    setUser(userResponse.data);
    return userResponse.data;
  };

  const refreshUser = async () => {
    const response = await apiClient.get("/auth/me");
    setUser(response.data);
    localStorage.setItem("current_user", JSON.stringify(response.data));
    return response.data;
  };

  const logout = () => {
    localStorage.removeItem("access_token");
    localStorage.removeItem("current_user");
    setUser(null);
  };

  return <AuthContext.Provider value={{ user, loading, login, logout, refreshUser }}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const value = useContext(AuthContext);
  if (!value) throw new Error("useAuth must be used inside AuthProvider");
  return value;
}
