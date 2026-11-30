import { Avatar, Box, Button, Chip, Stack, Typography } from "@mui/material";
import LocalParkingIcon from "@mui/icons-material/LocalParking";
import LogoutIcon from "@mui/icons-material/Logout";
import SensorsIcon from "@mui/icons-material/Sensors";
import { NavLink, useNavigate } from "react-router-dom";
import { clearSession, sessionHome, useSession } from "../../services/session";

const navigationStyle = {
  whiteSpace: "nowrap",
  textTransform: "none",
  "&[aria-current=page]": { bgcolor: "#eaf1ff", color: "primary.main", fontWeight: 800 },
};

function Navbar() {
  const navigate = useNavigate();
  const user = useSession()?.user;

  const handleLogout = () => {
    clearSession();
    navigate("/login", { replace: true });
  };

  return (
    <Box component="header" sx={{
      minHeight: 72, display: "flex", alignItems: "center", justifyContent: "space-between",
      flexWrap: "wrap", columnGap: 2, rowGap: 1, px: { xs: 2, md: 4 }, py: 1.5,
      bgcolor: "white", borderBottom: "1px solid #E5E7EB",
    }}>
      <Stack direction="row" spacing={1} sx={{ alignItems: "center" }}>
        <LocalParkingIcon color="primary" />
        <Typography variant="h6" sx={{ fontWeight: 800 }}>SmartParking</Typography>
      </Stack>

      <Stack component="nav" aria-label="Main navigation" direction="row"
        sx={{ gap: 0.75, order: { xs: 1, sm: 0 }, flexBasis: { xs: "100%", sm: "auto" }, flexGrow: 1 }}>
        {user && <Button component={NavLink} to={sessionHome(user.role)} sx={navigationStyle}>Dashboard</Button>}
        <Button component={NavLink} to="/monitoring" startIcon={<SensorsIcon />} sx={navigationStyle}>
          Live Monitoring
        </Button>
      </Stack>

      {user ? (
        <Stack direction="row" spacing={1.5} sx={{ alignItems: "center" }}>
          <Box sx={{ display: { xs: "none", sm: "block" }, textAlign: "right" }}>
            <Typography variant="body2" sx={{ fontWeight: 700 }}>{user.fullName}</Typography>
            <Chip label={user.role} size="small" sx={{ mt: 0.5, textTransform: "capitalize" }} />
          </Box>
          <Avatar sx={{ display: { xs: "none", sm: "flex" }, bgcolor: "primary.main" }}>
            {user.fullName.charAt(0).toUpperCase()}
          </Avatar>
          <Button variant="outlined" startIcon={<LogoutIcon />} onClick={handleLogout}>Logout</Button>
        </Stack>
      ) : (
        <Button component={NavLink} to="/login" variant="outlined">Sign in</Button>
      )}
    </Box>
  );
}

export default Navbar;
