import axios from "axios";

const api = axios.create({ baseURL: "/api" });

export const getSensorLatest = () => api.get("/sensors/latest");
export const getSensorHistory = (device_id, limit = 60) =>
  api.get("/sensors/history", { params: { device_id, limit } });

export const getDevices = () => api.get("/devices");
export const updateDevice = (device_id, data) => api.patch(`/devices/${device_id}`, data);
export const deleteDevice = (device_id) => api.delete(`/devices/${device_id}`);
export const quarantineDevice = (device_id) => api.post(`/devices/${device_id}/quarantine`);
export const releaseDevice = (device_id) => api.post(`/devices/${device_id}/release`);

export const getAlerts = (params) => api.get("/alerts", { params });
export const getUnresolvedCount = () => api.get("/alerts/count/unresolved");
export const resolveAlert = (id) => api.patch(`/alerts/${id}/resolve`);

export const getNetworkEvents = (params) => api.get("/network/events", { params });
export const getNetworkStats = () => api.get("/network/stats");

export const simulateNormal = () => api.post("/simulate/normal");
export const simulateAttack = () => api.post("/simulate/attack");
export const simulateDevices = () => api.post("/simulate/devices");
export const simulateNetwork = () => api.post("/simulate/network");
export const simulateAlerts = () => api.post("/simulate/alerts");
export const simulateReset = () => api.post("/simulate/reset");
