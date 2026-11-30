import { Alert, Box, Card, CardContent, Chip, Stack, Typography } from "@mui/material";
import { useEffect, useState } from "react";
import api from "../services/api";

const states = {
  free: { label: "Free", fill: "#0b8178", text: "#fff" },
  occupied: { label: "Occupied", fill: "#aa4b35", text: "#fff" },
  unknown: { label: "Unknown", fill: "#596c81", text: "#fff" },
};

const connections = {
  connecting: "Connecting",
  connected: "Connected",
  reconnecting: "Reconnecting",
  unknown: "Unknown",
};

function LiveOccupancy({ parkingLots }) {
  const [view, setView] = useState({ status: "loading", rows: [] });

  useEffect(() => {
    const controller = new AbortController();
    let timer;
    async function refresh() {
      try {
        const { data } = await api.get("/occupancy", {
          signal: controller.signal,
          timeout: 8000,
          authenticated: false,
        });
        if (!controller.signal.aborted) setView({ status: "ready", rows: data });
      } catch {
        if (!controller.signal.aborted) setView({ status: "unavailable", rows: [] });
      } finally {
        if (!controller.signal.aborted) timer = setTimeout(refresh, 15000);
      }
    }
    timer = setTimeout(refresh, 0);
    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, []);

  const first = view.rows[0];
  const parkingLot = parkingLots.find((lot) => lot.lotId === first?.lotId);
  const counts = { free: 0, occupied: 0, unknown: 0 };
  for (const row of view.rows) counts[row.occupancy] += 1;

  return (
    <Card component="section" aria-labelledby="live-occupancy-title" sx={{ borderRadius: 4, mb: 4 }}>
      <CardContent>
        <Typography id="live-occupancy-title" variant="h6" fontWeight={800}>
          Live parking availability
        </Typography>
        {view.status === "loading" && <Typography>Checking the occupancy feed…</Typography>}
        {view.status === "unavailable" && <Alert severity="warning">The occupancy feed is unavailable.</Alert>}
        {view.status === "ready" && !first && <Typography>No mapped spaces are available.</Typography>}
        {first && (
          <Stack spacing={1.5} mt={1}>
            <Typography fontWeight={700}>
              {parkingLot?.lotName || `Parking lot ${first.lotId}`}
              {first.sourceMode === "video" && " · Recorded video"}
            </Typography>
            <Typography variant="body2" color="text.secondary">
              {first.sourceMode === "video" ? "Video source" : "Camera"} {connections[first.connectionStatus].toLowerCase()}
              {" · Updated "}<time dateTime={first.publishedAt}>{new Date(first.publishedAt).toLocaleString()}</time>
              {first.observedAt && <>{" · Observed "}<time dateTime={first.observedAt}>
                {new Date(first.observedAt).toLocaleString()}
              </time></>}
            </Typography>
            {first.processingStatus !== "ok" && (
              <Alert severity="warning">The feed has no current occupancy reading.</Alert>
            )}
            <Stack direction="row" gap={1} flexWrap="wrap">
              {Object.entries(states).map(([key, style]) => (
                <Chip key={key} label={`${style.label} ${counts[key]}`}
                  sx={{ bgcolor: style.fill, color: style.text, fontWeight: 700 }} />
              ))}
            </Stack>
            <Box component="svg" role="img" aria-label="Schematic of monitored parking spaces"
              viewBox={`0 0 ${first.frameSize.width} ${first.frameSize.height}`}
              sx={{ width: "100%", height: { xs: 220, sm: 280 }, borderRadius: 2, bgcolor: "#eaf0f5" }}>
              {view.rows.map((row) => {
                const style = states[row.occupancy];
                const center = [0, 1].map((i) =>
                  row.pixelPolygon.reduce((sum, point) => sum + point[i], 0) / row.pixelPolygon.length,
                );
                return (
                  <g key={row.slotId} aria-label={`Space ${row.slotId}, ${style.label}`}>
                    <polygon points={row.pixelPolygon.map((point) => point.join(",")).join(" ")}
                      fill={style.fill} stroke="#fff" strokeWidth="2">
                      <title>{`Space ${row.slotId}: ${style.label}`}</title>
                    </polygon>
                    <text x={center[0]} y={center[1]} fill={style.text} fontSize="16"
                      textAnchor="middle" dominantBaseline="central" pointerEvents="none">
                      {row.slotId}
                    </text>
                  </g>
                );
              })}
            </Box>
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
