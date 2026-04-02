import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../../hooks/useAuth";

export function TopNav() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => { logout(); navigate("/login"); };

  return (
    <nav className="border-b border-gray-200 bg-white">
      <div className="mx-auto flex h-14 max-w-7xl items-center justify-between px-4">
        <Link to="/teams" className="text-xl font-bold text-gray-900">Flow</Link>
        <div className="flex items-center gap-4">
          {user && <span className="text-sm text-gray-600">{user.name}</span>}
          <button onClick={handleLogout} className="rounded-md px-3 py-1.5 text-sm text-gray-600 hover:bg-gray-100">Log out</button>
        </div>
      </div>
    </nav>
  );
}
