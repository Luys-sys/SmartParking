import { Alert, Box, Button, Card, CardContent, Chip, Divider, Stack, TextField, Typography } from "@mui/material";
import ShieldOutlinedIcon from "@mui/icons-material/ShieldOutlined";
import SensorsIcon from "@mui/icons-material/Sensors";
import { useEffect, useId, useState } from "react";
import api from "../services/api";
import { useSession } from "../services/session";
import { previewOrigin } from "../services/preview";
import CameraFeed from "./CameraFeed";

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

const sourceLabels = {
  video: "Recorded demo video",
  rtsp_replay: "Recorded RTSP Replay",
  rtsp: "Live camera",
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

const overlays = {
  false: { label: "Reserved", stroke: "#172b4d", dash: "5 3" },
  true: { label: "Your reservation", stroke: "#401381", dash: undefined },
};

function ParkingMap({ rows, frameSize, bookings, names }) {
  const descriptionId = useId();
  const description = (row) => {
    const booking = overlays[bookings?.get(row.slotId)];
    const name = names.get(row.slotId);
    return `Space ${row.slotId}, ${states[row.occupancy].label}${booking ? `, ${booking.label}` : ""}${name ? `, ${name}` : ""}`;
  };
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
        {rows.map(description).join(". ")}
      </desc>
      {rows.map((row) => {
        const style = states[row.occupancy];
        const booking = overlays[bookings?.get(row.slotId)];
        const center = [0, 1].map((i) =>
          row.pixelPolygon.reduce((sum, point) => sum + point[i], 0) / row.pixelPolygon.length,
        );
        return (
          <g key={row.slotId} aria-label={description(row)}>
            <polygon points={row.pixelPolygon.map((point) => point.join(",")).join(" ")}
              fill={style.fill} stroke={booking?.stroke ?? "#fff"} strokeWidth={booking ? 4 : 2}
              strokeDasharray={booking?.dash} vectorEffect="non-scaling-stroke">
              <title>{description(row)}</title>
            </polygon>
            <text x={center[0]} y={center[1]} fill="#fff" fontSize={(names.get(row.slotId)?.length ?? 0) > 6 ? 12 : 16} fontWeight="700"
              textAnchor="middle" dominantBaseline="central" pointerEvents="none">
              {names.get(row.slotId) ?? row.slotId}
            </text>
          </g>
        );
      })}
    </Box>
  );
}

function localDateTime(value) {
  const date = new Date(value);
  return new Date(date.getTime() - date.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
}

function MonitoredSpaces({ rows, accountId, bookingWindow }) {
  const { lotId, frameSize } = rows[0];
  const [window, setWindow] = useState(() => {
    const now = new Date();
    return {
      start: localDateTime(bookingWindow?.start ?? now),
      end: localDateTime(bookingWindow?.end ?? now.getTime() + 3600000),
    };
  });
  const [draft, setDraft] = useState(window);
  const [result, setResult] = useState(null);
  const [names, setNames] = useState(() => new Map());
  const start = new Date(draft.start);
  const end = new Date(draft.end);
  const valid = end > start && end - start <= 31 * 86400000;
  const bookings = result?.window === window ? result.bookings : undefined;

  useEffect(() => {
    if (!accountId) return;
    const controller = new AbortController();
    function refresh() {
      api.get(`/ParkingLots/${lotId}/slots`, { signal: controller.signal, timeout: 8000 }).then(({ data }) => {
        if (!controller.signal.aborted) setNames(new Map(data.map((space) => [space.slotId, space.slotNumber])));
      }).catch(() => {
        if (!controller.signal.aborted) setNames(new Map());
      });
    }
    refresh();
    const timer = setInterval(refresh, 15000);
    return () => {
      clearInterval(timer);
      controller.abort();
    };
  }, [accountId, lotId]);

  useEffect(() => {
    if (!accountId) return;
    const controller = new AbortController();
    const query = new URLSearchParams({
      startTime: new Date(window.start).toISOString(), endTime: new Date(window.end).toISOString(),
    });
    async function refresh() {
      try {
        const { data } = await api.get(`/Reservations/map/${lotId}?${query}`, {
          signal: controller.signal, timeout: 8000,
        });
        const bookings = new Map(data.map(({ slotId, reservedByYou }) => [slotId, reservedByYou]));
        if (!controller.signal.aborted) setResult({ window, bookings });
      } catch {
        if (!controller.signal.aborted) setResult({ window, bookings: null });
      }
    }
    refresh();
    const timer = setInterval(refresh, 15000);
    return () => {
      clearInterval(timer);
      controller.abort();
    };
  }, [accountId, lotId, window]);

  return (
    <Stack spacing={1.5}>
      {accountId && (
        <Box component="form" aria-label="Reservations for selected time" onSubmit={(event) => {
          event.preventDefault();
          if (valid) setWindow(draft);
        }}>
          <Stack direction={{ xs: "column", sm: "row" }} spacing={1}>
            <TextField size="small" type="datetime-local" label="Window start" value={draft.start} required
              slotProps={{ inputLabel: { shrink: true } }}
              onChange={(event) => setDraft({ ...draft, start: event.target.value })} />
            <TextField size="small" type="datetime-local" label="Window end" value={draft.end} required
              slotProps={{ inputLabel: { shrink: true } }}
              onChange={(event) => setDraft({ ...draft, end: event.target.value })} />
            <Button type="submit" variant="outlined" disabled={!valid}>Show reservations</Button>
          </Stack>
          <Typography variant="body2" color="text.secondary" role="status" sx={{ mt: 0.75 }}>
            {valid ? `Showing bookings from ${new Date(window.start).toLocaleString()} to ${new Date(window.end).toLocaleString()} (local time).`
              : "Select an end after the start, within 31 days."}
            {bookings === undefined && " Checking bookings…"}
            {bookings === null && " Booking information is unavailable."}
          </Typography>
        </Box>
      )}
      <ParkingMap rows={rows} frameSize={frameSize} bookings={bookings} names={names} />
      <Stack component="ul" aria-label="Map legend" direction="row" sx={{ listStyle: "none", flexWrap: "wrap", gap: 1.5 }}>
        {Object.values(states).filter((state) => state.fill).map(({ label, fill }) => (
          <Stack component="li" key={label} direction="row" spacing={0.5} sx={{ alignItems: "center" }}>
            <Box aria-hidden="true" sx={{ width: 16, height: 12, bgcolor: fill, borderRadius: 0.25 }} />
            <Typography variant="caption">{label}</Typography>
          </Stack>
        ))}
        {accountId && Object.values(overlays).map(({ label, stroke, dash }) => (
          <Stack component="li" key={label} direction="row" spacing={0.5} sx={{ alignItems: "center" }}>
            <Box aria-hidden="true" sx={{ width: 16, height: 12, border: `2px ${dash ? "dashed" : "solid"} ${stroke}` }} />
            <Typography variant="caption">{label}</Typography>
          </Stack>
        ))}
      </Stack>
      {accountId && bookings && (
        <Stack component="ul" aria-label="Space and reservation status" direction="row" sx={{ listStyle: "none", flexWrap: "wrap", gap: 1 }}>
          {rows.map(({ slotId, occupancy }) => (
            <Chip component="li" key={slotId} size="small" variant="outlined"
              label={`Space ${slotId} · ${states[occupancy].label} · ${overlays[bookings.get(slotId)]?.label ?? "Unreserved"}`} />
          ))}
        </Stack>
      )}
    </Stack>
  );
}

function FeedDetails({ first, localPreview }) {
  if (localPreview) {
    return (
      <Stack component="section" aria-label="Feed status" spacing={0.75}>
        <Stack direction="row" sx={{ gap: 0.75, flexWrap: "wrap" }}>
          <Chip size="small" label={sourceLabels[first?.sourceMode] ?? "Source unavailable"} />
          <Chip size="small" label={connections[first?.connectionStatus] ?? "Connection unavailable"}
            color={first?.connectionStatus === "connected" ? "success" : "default"} />
          <Chip size="small" label={processing[first?.processingStatus] ?? "Processing unavailable"} />
        </Stack>
        {first && (
          <Stack direction="row" sx={{ columnGap: 1.5, rowGap: 0.25, flexWrap: "wrap" }}>
            {first.frameId && (
              <Typography variant="caption" sx={{ overflowWrap: "anywhere" }}>
                Frame ID <Box component="code" data-frame-id={first.frameId}>{first.frameId}</Box>
              </Typography>
            )}
            {first.observedAt && (
              <Typography variant="caption" color="text.secondary">
                Captured at <time dateTime={first.observedAt}>{new Date(first.observedAt).toLocaleString()}</time>
              </Typography>
            )}
            <Typography variant="caption" color="text.secondary">
              Last publication <time dateTime={first.publishedAt}>{new Date(first.publishedAt).toLocaleString()}</time>
            </Typography>
          </Stack>
        )}
      </Stack>
    );
  }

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
          <Box component="dd">{sourceLabels[first?.sourceMode] ?? "Unavailable"}</Box>
          <Box component="dt">Camera connection</Box>
          <Box component="dd">{connections[first?.connectionStatus] ?? "Unavailable"}</Box>
          <Box component="dt">Processing</Box>
          <Box component="dd">{processing[first?.processingStatus] ?? "Unavailable"}</Box>
          <Box component="dt">Last publication</Box>
          <Box component="dd">
            {first
              ? <time dateTime={first.publishedAt} title={first.publishedAt}>{new Date(first.publishedAt).toLocaleString()}</time>
              : "—"}
          </Box>
          {first?.frameId && <>
            <Box component="dt">Frame ID</Box>
            <Box component="dd" sx={{ overflowWrap: "anywhere", maxWidth: "20ch" }} data-frame-id={first.frameId}>
              {first.frameId}
            </Box>
            <Box component="dt">Captured at</Box>
            <Box component="dd"><time dateTime={first.observedAt} title={first.observedAt}>
              {new Date(first.observedAt).toLocaleString()}
            </time></Box>
          </>}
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
          Face and plate redaction can miss small, rotated, or obscured details. The public map contains only slot geometry.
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

function LiveOccupancy({ parkingLots = [], detailed = false, bookingWindow }) {
  const [view, setView] = useState({ status: "loading", rows: [] });
  const user = useSession()?.user;
  const accountId = ["driver", "provider"].includes(user?.role) ? user.userId : undefined;
  const localPreview = Boolean(detailed && previewOrigin && user?.role === "provider");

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
    const timer = setInterval(refresh, localPreview ? 2000 : 15000);
    return () => {
      clearTimeout(initial);
      clearInterval(timer);
      controller.abort();
    };
  }, [localPreview]);

  const first = view.rows[0];
  const map = first && (
    <MonitoredSpaces key={`${first.lotId}-${accountId}-${bookingWindow?.revision}`}
      rows={view.rows} accountId={accountId} bookingWindow={bookingWindow} />
  );
  const parkingLot = parkingLots.find((lot) => lot.lotId === first?.lotId);
  const lotName = first ? (parkingLot?.lotName || `Parking lot ${first.lotId}`) : undefined;
  const counts = { total: view.rows.length, free: 0, occupied: 0, unknown: 0 };
  for (const row of view.rows) counts[row.occupancy] += 1;

  if (detailed) {
    const mapCard = (
      <Card sx={{ borderRadius: 3, minWidth: 0 }}>
        <CardContent sx={{ p: { xs: 2, sm: 2.5 } }}>
          <Stack direction="row" sx={{ gap: 1, alignItems: "center", justifyContent: "space-between", mb: 1.75, flexWrap: "wrap" }}>
            <Typography component="h2" variant="h6" sx={{ fontWeight: 800 }}>Live availability map</Typography>
            {lotName && <Typography variant="body2" color="text.secondary">{lotName}</Typography>}
          </Stack>
          {map ?? <Typography variant="body2" color="text.secondary">The map appears when mapped spaces are available.</Typography>}
          <Typography variant="body2" color="text.secondary" sx={{ mt: 1.75 }}>
            Occupied describes a vehicle observed in a space. Reserved describes a booking for a time window.
          </Typography>
          <Typography variant="body2" color="text.secondary">The schematic uses camera pixels.</Typography>
        </CardContent>
      </Card>
    );
    const feedCard = (
      <Card sx={{ borderRadius: 3, minWidth: 0 }}>
        <CardContent sx={{ p: { xs: 2, sm: 2.5 } }}>
          <FeedDetails first={first} />
        </CardContent>
      </Card>
    );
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
        <Box sx={{
          display: "grid", gridTemplateColumns: { xs: "minmax(0, 1fr)", md: "minmax(0, 1fr) minmax(300px, 0.64fr)" },
          alignItems: "start", gap: 2.5,
        }}>
          {localPreview
            ? <CameraFeed key={accountId} rows={view.rows} details={<FeedDetails first={first} localPreview />} />
            : mapCard}
          {localPreview ? mapCard : feedCard}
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
              {sourceLabels[first.sourceMode] && ` · ${sourceLabels[first.sourceMode]}`}
            </Typography>
            <Typography variant="body2" color="text.secondary">
              {first.sourceMode === "rtsp" ? "Camera" : "Video source"} {(connections[first.connectionStatus] ?? "Unknown").toLowerCase()}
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
            {map}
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
