import { useState } from "react";
import { useNavigate, Link } from "react-router-dom";
import { RegisterForm } from "../components/auth/RegisterForm";
import { register, login, getMe } from "../api/auth";
import { useAuthStore } from "../stores/auth";

export default function RegisterPage() {
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();
  const { setTokens, setUser } = useAuthStore();

  const handleSubmit = async (email: string, password: string, name: string) => {
    setLoading(true);
    setError("");
    try {
      await register(email, password, name);
      const tokens = await login(email, password);
      setTokens(tokens.access_token, tokens.refresh_token);
      const user = await getMe();
      setUser(user);
      navigate("/teams");
    } catch (err: any) {
      setError(err.response?.data?.detail || "Registration failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-gray-50">
      <div className="w-full max-w-sm space-y-6">
        <div className="text-center">
          <h1 className="text-3xl font-bold text-gray-900">Flow</h1>
          <p className="mt-2 text-gray-600">Create your account</p>
        </div>
        <RegisterForm onSubmit={handleSubmit} error={error} loading={loading} />
        <p className="text-center text-sm text-gray-600">
          Already have an account?{" "}
          <Link to="/login" className="text-blue-600 hover:underline">Log in</Link>
        </p>
      </div>
    </div>
  );
}
