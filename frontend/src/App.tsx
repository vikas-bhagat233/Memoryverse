import { Navigate, Route, Routes } from "react-router-dom";
import AppShell from "./components/layout/AppShell";
import Landing from "./pages/Landing";
import Login from "./pages/Login";
import Overview from "./pages/Overview";
import AgentManagement from "./pages/AgentManagement";
import MemoryExplorer from "./pages/MemoryExplorer";
import MemoryNetwork from "./pages/MemoryNetwork";
import AgentPlayground from "./pages/AgentPlayground";
import ExecutionHistory from "./pages/ExecutionHistory";
import Analytics from "./pages/Analytics";
import BenchmarkLab from "./pages/BenchmarkLab";
import MCPIntegration from "./pages/MCPIntegration";
import SettingsPage from "./pages/Settings";

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Landing />} />
      <Route path="/login" element={<Login />} />
      <Route path="/app" element={<AppShell />}>
        <Route index element={<Overview />} />
        <Route path="agents" element={<AgentManagement />} />
        <Route path="memories" element={<MemoryExplorer />} />
        <Route path="network" element={<MemoryNetwork />} />
        <Route path="playground" element={<AgentPlayground />} />
        <Route path="history" element={<ExecutionHistory />} />
        <Route path="analytics" element={<Analytics />} />
        <Route path="benchmark" element={<BenchmarkLab />} />
        <Route path="mcp" element={<MCPIntegration />} />
        <Route path="settings" element={<SettingsPage />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
