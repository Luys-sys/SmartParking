import { Box, Container, Typography } from "@mui/material";
import LiveOccupancy from "../components/LiveOccupancy";
import Navbar from "../components/layout/Navbar";

function LiveMonitoring() {
  return (
    <>
      <Navbar />
      <Box component="main" sx={{ minHeight: "calc(100vh - 72px)", bgcolor: "#F5F7FA", py: { xs: 3, md: 4 } }}>
        <Container maxWidth="xl" sx={{ maxWidth: 1440 }}>
          <Typography component="h1" variant="h4" sx={{ fontWeight: 800, mb: 0.75 }}>
            Smart Parking Live Monitoring
          </Typography>
          <Typography color="text.secondary" sx={{ mb: 2.5 }}>
            Live physical availability for the spaces covered by the edge camera.
          </Typography>
          <LiveOccupancy detailed />
        </Container>
      </Box>
    </>
  );
}

export default LiveMonitoring;
