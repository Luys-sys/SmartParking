import { Alert, Box, Card, CardContent, Chip, Divider, Stack, Typography } from "@mui/material";
import ShieldOutlinedIcon from "@mui/icons-material/ShieldOutlined";
import SensorsIcon from "@mui/icons-material/Sensors";
import { useEffect, useId, useState } from "react";
import api from "../services/api";

const states = {
  total: { label: "Total", valueColor: "#172b4d", background: "#edf3fb" },
  free: { label: "Free", valueColor: "#09645e", background: "#e6f5f2", fill: "#147a71" },
  occupied: { label: "Occupied", valueColor: "#913e2a", background: "#fbeee8", fill: "#a74a35" },
  unknown: { label: "Unknown", valueColor: "#45586d", background: "#edf1f5", fill: "#596c81" },
};

const connections = {
  connecting: "Connecting",
  connected: "Connected",
  reconnecting: "Reconnecting",
  unknown: "Unknown",
};

const processing = {
  ok: "Processing normally",
  waiting: "Waiting for a frame",
  invalid_frame: "Invalid frame",
  privacy_error: "Privacy processing failed",
  inference_error: "Vehicle analysis failed",
  disconnected: "Source disconnected",
  stale: "Stale observation",
};

function privacyStatus(status) {
  switch (status) {
    case "ok":
    case "inference_error":
      return "Redaction applied before vehicle analysis";
    case "invalid_frame":
      return "Invalid frame rejected before analysis";
    case "privacy_error":
      return "Vehicle analysis skipped after a redaction failure";
    default:
      return "No current frame available";
  }
}

function ParkingMap({ rows, frameSize }) {
  const descriptionId = useId();
  return (
    <Box component="svg" role="img" aria-label="Schematic of monitored parking spaces"
      aria-describedby={descriptionId}
      viewBox={`0 0 ${frameSize.width} ${frameSize.height}`}
      sx={{
        display: "block", width: "100%", maxHeight: 340, borderRadius: 2,
        border: "1px solid #dce5ee", bgcolor: "#edf3f9",
        backgroundImage: "radial-gradient(#c6d4e2 1px, transparent 1px)",
        backgroundSize: "16px 16px",
      }}>
      <desc id={descriptionId}>
        {rows.map((row) => `Space ${row.slotId}: ${states[row.occupancy].label}`).join(". ")}
      </desc>
      {rows.map((row) => {
        const style = states[row.occupancy];
        const center = [0, 1].map((i) =>
          row.pixelPolygon.reduce((sum, point) => sum + point[i], 0) / row.pixelPolygon.length,
        );
        return (
          <g key={row.slotId} aria-label={`Space ${row.slotId}, ${style.label}`}>
            <polygon points={row.pixelPolygon.map((point) => point.join(",")).join(" ")}
              fill={style.fill} stroke="#fff" strokeWidth="2" vectorEffect="non-scaling-stroke">
              <title>{`Space ${row.slotId}: ${style.label}`}</title>
            </polygon>
            <text x={center[0]} y={center[1]} fill="#fff" fontSize="16" fontWeight="700"
              textAnchor="middle" dominantBaseline="central" pointerEvents="none">
              {row.slotId}
            </text>
          </g>
        );
      })}
    </Box>
  );
}

function FeedDetails({ first }) {
  return (
    <Stack spacing={2}>
      <Box>
        <Stack direction="row" spacing={1} sx={{ alignItems: "center", mb: 1 }}>
          <SensorsIcon color="primary" fontSize="small" />
          <Typography component="h2" sx={{ fontWeight: 800 }}>Feed status</Typography>
        </Stack>
        <Box component="dl" sx={{
          m: 0, display: "grid", gridTemplateColumns: "minmax(0, 1fr) auto",
          gap: 1, fontSize: "0.875rem", "& dd": { m: 0, fontWeight: 700, textAlign: "right" },
          "& dt": { color: "text.secondary" },
        }}>
          <Box component="dt">Source</Box>
          <Box component="dd">{first?.sourceMode === "video" ? "Recorded demo video" : first ? "Live camera" : "Unavailable"}</Box>
          <Box component="dt">Camera connection</Box>
          <Box component="dd">{connections[first?.connectionStatus] ?? "Unavailable"}</Box>
          <Box component="dt">Processing</Box>
          <Box component="dd">{processing[first?.processingStatus] ?? "Unavailable"}</Box>
          <Box component="dt">Last update</Box>
          <Box component="dd">
            {first
              ? <time dateTime={first.publishedAt}>{new Date(first.publishedAt).toLocaleString()}</time>
              : "—"}
          </Box>
        </Box>
        <Typography variant="body2" color="text.secondary" sx={{ mt: 1.5 }}>Refreshes every 15 seconds</Typography>
      </Box>
      <Divider />
      <Box component="section" aria-labelledby="privacy-protection-title">
        <Stack direction="row" spacing={1} sx={{ alignItems: "center", mb: 0.75 }}>
          <ShieldOutlinedIcon color="primary" fontSize="small" />
          <Typography id="privacy-protection-title" component="h2" sx={{ fontWeight: 800 }}>Privacy protection</Typography>
        </Stack>
        <Typography variant="body2" sx={{ fontWeight: 700, mb: 0.75 }}>{privacyStatus(first?.processingStatus)}</Typography>
        <Typography variant="body2" color="text.secondary">
          Face and plate redaction can miss small, rotated, or obscured details. Camera frames stay on the edge.
          This map contains only slot geometry.
        </Typography>
      </Box>
    </Stack>
  );
}

function StatusNotice({ status, first }) {
  if (status === "loading") return <Typography role="status">Checking the occupancy feed…</Typography>;
  if (status === "unavailable") return <Alert severity="warning">The occupancy feed is unavailable.</Alert>;
  if (!first) return <Alert severity="info">No monitored spaces match the parking inventory yet.</Alert>;
  if (first.processingStatus !== "ok") {
    return <Alert severity="warning">The feed has no current occupancy reading.</Alert>;
  }
  return null;
}

function LiveOccupancy({ parkingLots = [], detailed = false }) {
  const [view, setView] = useState({ status: "loading", rows: [] });

  useEffect(() => {
    const controller = new AbortController();
    async function refresh() {
      try {
        const { data } = await api.get("/occupancy", {
          signal: controller.signal,
          timeout: 8000,
          authenticated: false,
        });
        if (!Array.isArray(data)) throw new Error("Invalid occupancy response");
        if (!controller.signal.aborted) setView({ status: "ready", rows: data });
      } catch {
        if (!controller.signal.aborted) setView({ status: "unavailable", rows: [] });
      }
    }
    const initial = setTimeout(refresh, 0);
    const timer = setInterval(refresh, 15000);
    return () => {
      clearTimeout(initial);
      clearInterval(timer);
      controller.abort();
    };
  }, []);

  const first = view.rows[0];
  const parkingLot = parkingLots.find((lot) => lot.lotId === first?.lotId);
  const lotName = first ? (parkingLot?.lotName || `Parking lot ${first.lotId}`) : undefined;
  const counts = { total: view.rows.length, free: 0, occupied: 0, unknown: 0 };
  for (const row of view.rows) counts[row.occupancy] += 1;

  if (detailed) {
    return (
      <Stack component="section" aria-label="Live parking availability" spacing={2.5}>
        <Box component="dl" aria-label="Physical occupancy counts" sx={{
          m: 0, display: "grid", gridTemplateColumns: { xs: "repeat(2, minmax(0, 1fr))", sm: "repeat(4, minmax(0, 1fr))" }, gap: 1.5,
        }}>
          {Object.entries(states).map(([key, style]) => (
            <Box key={key} sx={{ bgcolor: style.background, color: style.valueColor, borderRadius: 2.5, px: 2.5, py: 1.75 }}>
              <Typography component="dt" variant="body2" sx={{ fontWeight: 700 }}>{style.label}</Typography>
              <Typography component="dd" variant="h4" sx={{ fontWeight: 800, m: 0 }}>
                {view.status === "ready" ? counts[key] : "—"}
              </Typography>
            </Box>
          ))}
        </Box>
        <StatusNotice status={view.status} first={first} />
        <Box sx={{ display: "grid", gridTemplateColumns: { xs: "1fr", md: "minmax(0, 1fr) minmax(300px, 0.55fr)" }, gap: 2.5 }}>
          <Card sx={{ borderRadius: 3 }}>
            <CardContent sx={{ p: { xs: 2, sm: 2.5 } }}>
              <Stack direction="row" sx={{ gap: 1, alignItems: "center", justifyContent: "space-between", mb: 1.75, flexWrap: "wrap" }}>
                <Typography component="h2" variant="h6" sx={{ fontWeight: 800 }}>Live availability map</Typography>
                {lotName && <Typography variant="body2" color="text.secondary">{lotName}</Typography>}
              </Stack>
              {first
                ? <ParkingMap rows={view.rows} frameSize={first.frameSize} />
                : <Typography variant="body2" color="text.secondary">The map appears when mapped spaces are available.</Typography>}
              <Typography variant="body2" color="text.secondary" sx={{ mt: 1.75 }}>
                Occupied describes a vehicle observed in a space. Reserved describes a booking for a time window.
              </Typography>
            </CardContent>
          </Card>
          <Card sx={{ borderRadius: 3 }}>
            <CardContent sx={{ p: { xs: 2, sm: 2.5 } }}>
              <FeedDetails first={first} />
            </CardContent>
          </Card>
        </Box>
      </Stack>
    );
  }

  return (
    <Card component="section" aria-labelledby="live-occupancy-title" sx={{ borderRadius: 4, mb: 4 }}>
      <CardContent>
        <Typography id="live-occupancy-title" variant="h6" sx={{ fontWeight: 800 }}>Live parking availability</Typography>
        <StatusNotice status={view.status} first={first} />
        {first && (
          <Stack spacing={1.5} sx={{ mt: 1 }}>
            <Typography sx={{ fontWeight: 700 }}>
              {lotName}
              {first.sourceMode === "video" && " · Recorded video"}
            </Typography>
            <Typography variant="body2" color="text.secondary">
              {first.sourceMode === "video" ? "Video source" : "Camera"} {(connections[first.connectionStatus] ?? "Unknown").toLowerCase()}
              {" · Updated "}<time dateTime={first.publishedAt}>{new Date(first.publishedAt).toLocaleString()}</time>
              {first.observedAt && <>{" · Observed "}<time dateTime={first.observedAt}>
                {new Date(first.observedAt).toLocaleString()}
              </time></>}
            </Typography>
            <Stack direction="row" sx={{ gap: 1, flexWrap: "wrap" }}>
              {Object.entries(states).map(([key, style]) => (
                <Chip key={key} label={`${style.label} ${counts[key]}`}
                  sx={{ bgcolor: style.background, color: style.valueColor, fontWeight: 700 }} />
              ))}
            </Stack>
            <ParkingMap rows={view.rows} frameSize={first.frameSize} />
            <Typography variant="body2" color="text.secondary">
              Camera-observed occupancy and reservations are tracked separately.
            </Typography>
          </Stack>
        )}
      </CardContent>
    </Card>
  );
}

export default LiveOccupancy;
