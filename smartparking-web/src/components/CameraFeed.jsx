import { Box, Button, Card, CardContent, Chip, Dialog, DialogContent, DialogTitle, Stack, Typography } from "@mui/material";
import CloseIcon from "@mui/icons-material/Close";
import FullscreenIcon from "@mui/icons-material/Fullscreen";
import VideocamOutlinedIcon from "@mui/icons-material/VideocamOutlined";
import { useEffect, useState } from "react";
import { readPreview, spaceSignature } from "../services/preview";

const stateLabels = { free: "Free", occupied: "Occupied", unknown: "Unknown" };

function PreviewImage({ frame, expanded }) {
  return (
    <Box sx={{
      position: "relative", aspectRatio: "16 / 9", overflow: "hidden", bgcolor: "#121c2a", borderRadius: 2,
      display: "grid", placeItems: "center", color: "#e8eef6",
      width: "100%", maxHeight: expanded ? "70dvh" : undefined,
    }}>
      {frame
        ? <Box component="img" src={frame.url} alt="Privacy-processed parking video frame with vehicle boxes and space polygons"
            data-preview-frame={frame.frameId} sx={{ display: "block", width: "100%", height: "100%", minHeight: 0, objectFit: "contain" }} />
        : <Stack role="status" spacing={1} sx={{ alignItems: "center", textAlign: "center", p: 2 }}>
            <VideocamOutlinedIcon sx={{ color: "#90a6bf", fontSize: 34 }} />
            <Typography>Camera preview unavailable</Typography>
            <Typography variant="body2" sx={{ color: "#b7c8db", maxWidth: 340 }}>
              A fresh, privacy-processed snapshot is required. Check the feed status and lot ownership.
            </Typography>
          </Stack>}
    </Box>
  );
}

function SpaceLabels({ spaces }) {
  if (!spaces?.length) return null;
  return (
    <Stack direction="row" component="ul" aria-label="Camera space names and states"
      sx={{ listStyle: "none", p: 0, m: 0, flexWrap: "wrap", gap: 1 }}>
      {spaces.map(({ slotId, occupancy, name }) => (
        <Chip component="li" key={slotId} variant="outlined" size="small"
          color={occupancy === "free" ? "success" : occupancy === "occupied" ? "warning" : "default"}
          label={`${name} · ID ${slotId} · ${stateLabels[occupancy]}`} />
      ))}
    </Stack>
  );
}

function CameraFeed({ rows, details }) {
  const first = rows[0];
  const { lotId, frameId, observedAt, publishedAt } = first ?? {};
  const ready = Boolean(frameId && first?.sourceMode === "rtsp_replay" && first.connectionStatus === "connected" &&
    first.processingStatus === "ok" && first.freshness === "fresh");
  const signature = spaceSignature(rows);
  const [received, setReceived] = useState(null);
  const [fullscreen, setFullscreen] = useState(false);
  const frame = ready && received?.frameId === frameId && received?.publishedAt === publishedAt &&
    received?.signature === signature ? received : null;

  useEffect(() => {
    if (!ready) return;
    const controller = new AbortController();
    let url;
    let version = 0;
    let nextTimer;
    let expiryTimer;
    function blank() {
      clearTimeout(expiryTimer);
      if (url) URL.revokeObjectURL(url);
      url = undefined;
      setReceived(null);
    }
    async function refresh() {
      if (document.hidden || controller.signal.aborted) return;
      const active = ++version;
      let packet;
      try {
        packet = await readPreview({ lotId, frameId, observedAt, publishedAt, signature }, controller.signal);
      } catch {
        // A failed check clears the previous image.
      }
      if (controller.signal.aborted || active !== version || document.hidden) return;
      if (packet) {
        try {
          if (!url) {
            const bytes = Uint8Array.from(atob(packet.png), (character) => character.charCodeAt(0));
            url = URL.createObjectURL(new Blob([bytes], { type: "image/png" }));
            setReceived({ ...packet, png: undefined, url, publishedAt, signature });
          }
          clearTimeout(expiryTimer);
          expiryTimer = setTimeout(blank, Math.min(5000, Date.parse(packet.expiresAt) - Date.now()));
        } catch {
          blank();
        }
      } else {
        blank();
      }
      nextTimer = setTimeout(refresh, 1600);
    }
    function checkVisibility() {
      version++;
      clearTimeout(nextTimer);
      blank();
      if (!document.hidden) refresh();
    }
    document.addEventListener("visibilitychange", checkVisibility);
    nextTimer = setTimeout(refresh, 0);
    return () => {
      controller.abort();
      clearTimeout(nextTimer);
      clearTimeout(expiryTimer);
      document.removeEventListener("visibilitychange", checkVisibility);
      if (url) URL.revokeObjectURL(url);
    };
  }, [ready, lotId, frameId, observedAt, publishedAt, signature]);

  return (
    <Card component="section" aria-label="Camera feed" sx={{ borderRadius: 3, minWidth: 0 }}>
      <CardContent sx={{ p: { xs: 2, sm: 2.5 } }}>
        <Stack spacing={1.5}>
          <Stack direction="row" sx={{ flexWrap: "wrap", gap: 1, justifyContent: "space-between", alignItems: "center" }}>
            <Box>
              <Typography component="h2" variant="h6" sx={{ fontWeight: 800 }}>Camera feed</Typography>
              <Typography variant="body2" color="text.secondary">Local preview of the 15-second occupancy publication</Typography>
            </Box>
            <Button startIcon={<FullscreenIcon />} onClick={() => setFullscreen(true)} variant="outlined" size="small">
              Fullscreen
            </Button>
          </Stack>
          {details}
          <PreviewImage frame={frame} />
          <Stack direction="row" sx={{ flexWrap: "wrap", gap: 1 }}>
            <Chip size="small" color={frame ? "success" : "default"} label={frame ? "Synced to map" : "No preview image"} />
            {frame && <>
              <Chip size="small" label={`Vehicles ${frame.vehicles}`} />
              <Chip size="small" label={`Face masks ${frame.faceMasks}`} />
              <Chip size="small" label={`Plate masks ${frame.plateMasks}`} />
              <Chip size="small" label={`Fixed masks ${frame.fixedMasks}`} />
            </>}
          </Stack>
          <SpaceLabels spaces={frame?.spaces} />
          <Typography variant="body2" color="text.secondary">
            Blue boxes show detected vehicles. Gray covers mark detected faces, plates and configured privacy zones.
            The whole frame is pixelated. Detection can miss details.
          </Typography>
        </Stack>
      </CardContent>
      <Dialog fullScreen open={fullscreen} onClose={() => setFullscreen(false)} aria-labelledby="fullscreen-camera-title">
        <DialogTitle id="fullscreen-camera-title" sx={{ display: "flex", alignItems: "center", justifyContent: "space-between", gap: 1 }}>
          Camera feed
          <Button startIcon={<CloseIcon />} onClick={() => setFullscreen(false)}>Close fullscreen</Button>
        </DialogTitle>
        <DialogContent>
          <Stack spacing={1.5}>
            <PreviewImage frame={frame} expanded />
            <SpaceLabels spaces={frame?.spaces} />
            {frame && <Typography variant="body2" sx={{ overflowWrap: "anywhere" }}>Frame {frame.frameId}</Typography>}
          </Stack>
        </DialogContent>
      </Dialog>
    </Card>
  );
}

export default CameraFeed;
