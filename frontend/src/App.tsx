import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { useAuthStore } from "./stores/auth";
import { TopNav } from "./components/layout/TopNav";
import LoginPage from "./pages/LoginPage";
import RegisterPage from "./pages/RegisterPage";
import TeamsPage from "./pages/TeamsPage";
import TeamDashboardPage from "./pages/TeamDashboardPage";
import FlowDesignerPage from "./pages/FlowDesignerPage";
import TaskBoardPage from "./pages/TaskBoardPage";
import TeamSettingsPage from "./pages/TeamSettingsPage";

const queryClient = new QueryClient();

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated);
  if (!isAuthenticated) return <Navigate to="/login" replace />;
  return (
    <div className="min-h-screen bg-gray-50">
      <TopNav />
      {children}
    </div>
  );
}

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route path="/teams" element={<ProtectedRoute><TeamsPage /></ProtectedRoute>} />
          <Route path="/teams/:teamId/flows" element={<ProtectedRoute><TeamDashboardPage /></ProtectedRoute>} />
          <Route
            path="/teams/:teamId/flows/:flowId/design"
            element={
              <ProtectedRoute>
                <FlowDesignerPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/teams/:teamId/flows/:flowId/board"
            element={
              <ProtectedRoute>
                <TaskBoardPage />
              </ProtectedRoute>
            }
          />
          <Route path="/teams/:teamId/settings" element={<ProtectedRoute><TeamSettingsPage /></ProtectedRoute>} />
          <Route path="/" element={<Navigate to="/login" replace />} />
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  );
}

export default App;
