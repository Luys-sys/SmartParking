import { Navigate } from "react-router-dom";
import { sessionHome, useSession } from "../services/session";

function ProtectedRoute({ children, allowedRoles }) {
  const user = useSession()?.user;

  if (!user) return <Navigate to="/login" replace />;

  if (allowedRoles && !allowedRoles.includes(user.role)) {
    return <Navigate to={sessionHome(user.role)} replace />;
  }

  return children;
}

export default ProtectedRoute;
