import {
  Alert, Box, Button, Checkbox, Dialog, DialogActions, DialogContent, DialogTitle, FormControlLabel,
  MenuItem, Stack, TextField, Typography,
} from "@mui/material";
import { useEffect, useState } from "react";
import api from "../services/api";

const empty = { slotNumber: "", floorLevel: 1, slotType: "standard", bookable: true };

export default function ParkingSlotManager({ lot, onClose, onSaved }) {
  const path = `/ParkingLots/${lot.lotId}/slots`;
  const [slots, setSlots] = useState(null);
  const [draft, setDraft] = useState(empty);
  const [feedback, setFeedback] = useState(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    const controller = new AbortController();
    api.get(path, { signal: controller.signal }).then(({ data }) => setSlots(data)).catch(() => {
      if (!controller.signal.aborted) setFeedback({ severity: "error", text: "Could not load the spaces." });
    });
    return () => controller.abort();
  }, [path]);

  async function save(event) {
    event.preventDefault();
    setSaving(true);
    setFeedback(null);
    const { slotId, ...fields } = draft;
    const body = { ...fields, floorLevel: Number(fields.floorLevel) };
    try {
      const { data } = slotId ? await api.put(`${path}/${slotId}`, body) : await api.post(path, body);
      setSlots((current) => [...current.filter((slot) => slot.slotId !== data.slotId), data]
        .sort((first, second) => first.slotNumber.localeCompare(second.slotNumber)));
      setDraft(empty);
      setFeedback({ severity: "success", text: `Saved space ${data.slotNumber}.` });
      onSaved();
    } catch (error) {
      setFeedback({ severity: "error", text: error.response?.data?.message || "Could not save the space." });
    } finally {
      setSaving(false);
    }
  }

  return (
    <Dialog open onClose={onClose} fullWidth maxWidth="sm" aria-labelledby="manage-spaces-title">
      <DialogTitle id="manage-spaces-title">Manage spaces · {lot.lotName}</DialogTitle>
      <DialogContent>
        <Stack spacing={1.5}>
          {feedback && <Alert severity={feedback.severity}>{feedback.text}</Alert>}
          <Stack component="ul" spacing={0.5} sx={{ listStyle: "none", p: 0 }}>
            {slots?.map((slot) => (
              <Stack component="li" direction="row" key={slot.slotId} sx={{ justifyContent: "space-between", alignItems: "center" }}>
                <Typography variant="body2">
                  {slot.slotNumber} · ID {slot.slotId} · floor {slot.floorLevel} · {slot.slotType}
                  {!slot.bookable && " · Out of service"}
                </Typography>
                <Button onClick={() => setDraft(slot)} disabled={saving}>Edit {slot.slotNumber}</Button>
              </Stack>
            ))}
          </Stack>
          {slots && (
            <Box component="form" aria-label={draft.slotId ? "Edit space" : "Add space"} onSubmit={save}>
              <Stack spacing={1.5}>
                <Typography component="h3" variant="subtitle1">{draft.slotId ? "Edit space" : "Add space"}</Typography>
                <TextField label="Space name" value={draft.slotNumber} required
                  onChange={(event) => setDraft({ ...draft, slotNumber: event.target.value })}
                  slotProps={{ htmlInput: { maxLength: 10, pattern: "[A-Za-z0-9][A-Za-z0-9 _\\-]{0,9}" } }} />
                <TextField label="Floor" value={draft.floorLevel} type="number" required
                  onChange={(event) => setDraft({ ...draft, floorLevel: event.target.value })}
                  slotProps={{ htmlInput: { min: -100, max: 100 } }} />
                <TextField label="Space type" select value={draft.slotType}
                  onChange={(event) => setDraft({ ...draft, slotType: event.target.value })}>
                  {["standard", "disabled", "electric", "vip"].map((type) => <MenuItem key={type} value={type}>{type}</MenuItem>)}
                </TextField>
                <FormControlLabel label="Accept bookings"
                  control={<Checkbox checked={draft.bookable} onChange={(event) =>
                    setDraft({ ...draft, bookable: event.target.checked })} />} />
                <Stack direction="row" spacing={1}>
                  <Button type="submit" variant="contained" disabled={saving}>Save space</Button>
                  {draft.slotId && <Button onClick={() => setDraft(empty)} disabled={saving}>Add another</Button>}
                </Stack>
              </Stack>
            </Box>
          )}
        </Stack>
      </DialogContent>
      <DialogActions><Button onClick={onClose}>Close</Button></DialogActions>
    </Dialog>
  );
}
