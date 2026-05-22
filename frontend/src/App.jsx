import { Routes, Route, Navigate } from "react-router-dom";
import Navbar from "./components/Navbar";
import Dashboard from "./pages/Dashboard";
import NetworkMonitor from "./pages/NetworkMonitor";
import AlertLog from "./pages/AlertLog";
import Devices from "./pages/Devices";
import Camera from "./pages/Camera";
import { useWS } from "./hooks/useWS";

export default function App() {
  useWS(); // global WebSocket connection

  return (
    <div className="flex min-h-screen">
      <Navbar />
      <main className="flex-1 ml-56 p-6">
        <Routes>
          <Route path="/" element={<Navigate to="/dashboard" replace />} />
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/network" element={<NetworkMonitor />} />
          <Route path="/alerts" element={<AlertLog />} />
          <Route path="/devices" element={<Devices />} />
          <Route path="/camera" element={<Camera />} />
        </Routes>
      </main>
    </div>
  );
}
