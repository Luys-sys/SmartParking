import Navbar from "../components/layout/Navbar";
import ParkingSlotManager from "../components/ParkingSlotManager";
import {
  Alert,
  Box,
  Button,
  Card,
  CardContent,
  CircularProgress,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  Grid,
  IconButton,
  Stack,
  TextField,
  Tooltip,
  Typography,
} from "@mui/material";
import LocalParkingIcon from "@mui/icons-material/LocalParking";
import GarageIcon from "@mui/icons-material/Garage";
import AddLocationAltIcon from "@mui/icons-material/AddLocationAlt";
import EditIcon from "@mui/icons-material/Edit";
import DeleteIcon from "@mui/icons-material/Delete";
import { useCallback, useEffect, useState } from "react";
import api from "../services/api";
import { useSession } from "../services/session";

const emptyForm = {
  lotName: "",
  address: "",
  totalSpaces: "",
};

function ProviderDashboard() {
  const [parkingLots, setParkingLots] = useState([]);
  const [formData, setFormData] = useState(emptyForm);
  const [editData, setEditData] = useState(null);
  const [spaceLot, setSpaceLot] = useState(null);

  const [loadingLots, setIsLoading] = useState(true);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [deletingId, setDeletingId] = useState(null);

  const [errorMessage, setErrorMessage] = useState("");
  const [successMessage, setSuccessMessage] = useState("");

  const providerId = useSession()?.user.userId;

  const isLoading = Boolean(providerId) && loadingLots;
  const loadParkingLots = useCallback((signal) => {
    if (!providerId) return;
    return api.get(`/ParkingLots/provider/${providerId}`, { signal })
      .then(({ data }) => {
        if (!signal?.aborted) setParkingLots(data);
      })
      .catch((error) => {
        if (!signal?.aborted) {
          setErrorMessage(error.response?.data?.message || "Could not load your parking lots.");
        }
      })
      .finally(() => {
        if (!signal?.aborted) setIsLoading(false);
      });
  }, [providerId]);

  useEffect(() => {
    const controller = new AbortController();
    loadParkingLots(controller.signal);
    return () => controller.abort();
  }, [loadParkingLots]);

  const handleCreateChange = (event) => {
    const { name, value } = event.target;

    setFormData((currentData) => ({
      ...currentData,
      [name]: value,
    }));
  };

  const handleCreate = async (event) => {
    event.preventDefault();

    setErrorMessage("");
    setSuccessMessage("");

    const totalSpaces = Number(formData.totalSpaces);

    if (
      !formData.lotName.trim() ||
      !formData.address.trim() ||
      !Number.isInteger(totalSpaces) ||
      totalSpaces <= 0
    ) {
      setErrorMessage(
        "Please enter a parking name, address and valid number of spaces."
      );
      return;
    }

    try {
      setIsSubmitting(true);

      await api.post("/ParkingLots", {
        lotName: formData.lotName.trim(),
        address: formData.address.trim(),
        totalSpaces,
      });

      setFormData(emptyForm);
      setSuccessMessage("Parking lot created successfully.");

      setIsLoading(true);
      await loadParkingLots();
    } catch (error) {
      setErrorMessage(
        error.response?.data?.message ||
          "Could not create the parking lot."
      );
    } finally {
      setIsSubmitting(false);
    }
  };

  const openEditDialog = (parkingLot) => {
    setEditData({
      lotId: parkingLot.lotId,
      lotName: parkingLot.lotName,
      address: parkingLot.address,
      totalSpaces: parkingLot.totalSpaces,
    });
  };

  const handleEditChange = (event) => {
    const { name, value } = event.target;

    setEditData((currentData) => ({
      ...currentData,
      [name]: value,
    }));
  };

  const handleUpdate = async () => {
    const totalSpaces = Number(editData.totalSpaces);

    if (
      !editData.lotName.trim() ||
      !editData.address.trim() ||
      !Number.isInteger(totalSpaces) ||
      totalSpaces <= 0
    ) {
      setErrorMessage("Please enter valid parking lot information.");
      return;
    }

    try {
      setIsSubmitting(true);
      setErrorMessage("");

      await api.put(`/ParkingLots/${editData.lotId}`, {
        lotName: editData.lotName.trim(),
        address: editData.address.trim(),
        totalSpaces,
      });

      setEditData(null);
      setSuccessMessage("Parking lot updated successfully.");

      setIsLoading(true);
      await loadParkingLots();
    } catch (error) {
      setErrorMessage(
        error.response?.data?.message ||
          "Could not update the parking lot."
      );
    } finally {
      setIsSubmitting(false);
    }
  };

  const handleDelete = async (parkingLot) => {
    const confirmed = window.confirm(
      `Delete "${parkingLot.lotName}"?`
    );

    if (!confirmed) return;

    try {
      setDeletingId(parkingLot.lotId);
      setErrorMessage("");
      setSuccessMessage("");

      await api.delete(`/ParkingLots/${parkingLot.lotId}`);

      setSuccessMessage("Parking lot deleted successfully.");
      setIsLoading(true);
      await loadParkingLots();
    } catch (error) {
      setErrorMessage(
        error.response?.data?.message ||
          "Could not delete the parking lot."
      );
    } finally {
      setDeletingId(null);
    }
  };

  const totalSpaces = parkingLots.reduce(
    (sum, parkingLot) => sum + parkingLot.totalSpaces,
    0
  );

  return (
    <>
  <Navbar />
    <Box
      component="main"
      sx={{
        minHeight: "100vh",
        bgcolor: "#F5F7FA",
        p: { xs: 2, md: 4 },
      }}
    >
      <Typography variant="h4" fontWeight={800} mb={1}>
        Provider Dashboard
      </Typography>

      <Typography color="text.secondary" mb={4}>
        Add and manage the parking locations you provide.
      </Typography>

      {!providerId && (
        <Alert severity="error" sx={{ mb: 3 }}>Provider information was not found. Please log in again.</Alert>
      )}

      {errorMessage && (
        <Alert severity="error" sx={{ mb: 3 }}>
          {errorMessage}
        </Alert>
      )}

      {successMessage && (
        <Alert severity="success" sx={{ mb: 3 }}>
          {successMessage}
        </Alert>
      )}

      <Grid container spacing={3} mb={4}>
        <Grid item xs={12} sm={6}>
          <Card sx={{ borderRadius: 4 }}>
            <CardContent>
              <Stack direction="row" spacing={2} alignItems="center">
                <LocalParkingIcon color="primary" />
                <Box>
                  <Typography color="text.secondary">
                    My Parking Lots
                  </Typography>
                  <Typography variant="h4" fontWeight={800}>
                    {parkingLots.length}
                  </Typography>
                </Box>
              </Stack>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} sm={6}>
          <Card sx={{ borderRadius: 4 }}>
            <CardContent>
              <Stack direction="row" spacing={2} alignItems="center">
                <GarageIcon color="primary" />
                <Box>
                  <Typography color="text.secondary">
                    Total Spaces
                  </Typography>
                  <Typography variant="h4" fontWeight={800}>
                    {totalSpaces}
                  </Typography>
                </Box>
              </Stack>
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      <Grid container spacing={3}>
        <Grid item xs={12} md={5}>
          <Card sx={{ borderRadius: 4 }}>
            <CardContent sx={{ p: 3 }}>
              <Stack direction="row" spacing={1.5} mb={3}>
                <AddLocationAltIcon color="primary" />

                <Typography variant="h6" fontWeight={800}>
                  Add Parking Lot
                </Typography>
              </Stack>

              <Box component="form" onSubmit={handleCreate}>
                <TextField
                  name="lotName"
                  label="Parking name"
                  value={formData.lotName}
                  onChange={handleCreateChange}
                  fullWidth
                  required
                  sx={{ mb: 2 }}
                />

                <TextField
                  name="address"
                  label="Address"
                  value={formData.address}
                  onChange={handleCreateChange}
                  fullWidth
                  required
                  sx={{ mb: 2 }}
                />

                <TextField
                  name="totalSpaces"
                  label="Total spaces"
                  type="number"
                  value={formData.totalSpaces}
                  onChange={handleCreateChange}
                  inputProps={{ min: 1 }}
                  fullWidth
                  required
                  sx={{ mb: 3 }}
                />

                <Button
                  type="submit"
                  variant="contained"
                  size="large"
                  fullWidth
                  disabled={isSubmitting}
                >
                  {isSubmitting ? (
                    <CircularProgress size={24} color="inherit" />
                  ) : (
                    "Add Parking Lot"
                  )}
                </Button>
              </Box>
            </CardContent>
          </Card>
        </Grid>

        <Grid item xs={12} md={7}>
          <Card sx={{ borderRadius: 4 }}>
            <CardContent sx={{ p: 3 }}>
              <Typography variant="h6" fontWeight={800} mb={3}>
                My Parking Lots
              </Typography>

              {isLoading ? (
                <Box textAlign="center" py={6}>
                  <CircularProgress />
                </Box>
              ) : parkingLots.length === 0 ? (
                <Typography color="text.secondary">
                  You have not added any parking lots yet.
                </Typography>
              ) : (
                <Stack spacing={2}>
                  {parkingLots.map((parkingLot) => (
                    <Card
                      key={parkingLot.lotId}
                      component="article"
                      aria-label={parkingLot.lotName}
                      variant="outlined"
                      sx={{ borderRadius: 3 }}
                    >
                      <CardContent>
                        <Stack
                          direction="row"
                          justifyContent="space-between"
                          alignItems="flex-start"
                        >
                          <Box>
                            <Typography fontWeight={800}>
                              {parkingLot.lotName}
                            </Typography>

                            <Typography color="text.secondary">
                              {parkingLot.address}
                            </Typography>

                            <Typography mt={1}>
                              Spaces:{" "}
                              <strong>{parkingLot.totalSpaces}</strong>
                            </Typography>
                          </Box>

                          <Stack direction="row">
                            <Button onClick={() => setSpaceLot(parkingLot)}>Manage spaces</Button>
                            <Tooltip title="Edit">
                              <IconButton
                                aria-label={`Edit ${parkingLot.lotName}`}
                                onClick={() =>
                                  openEditDialog(parkingLot)
                                }
                              >
                                <EditIcon />
                              </IconButton>
                            </Tooltip>

                            <Tooltip title="Delete">
                              <IconButton
                                aria-label={`Delete ${parkingLot.lotName}`}
                                color="error"
                                disabled={
                                  deletingId === parkingLot.lotId
                                }
                                onClick={() =>
                                  handleDelete(parkingLot)
                                }
                              >
                                {deletingId === parkingLot.lotId ? (
                                  <CircularProgress size={20} />
                                ) : (
                                  <DeleteIcon />
                                )}
                              </IconButton>
                            </Tooltip>
                          </Stack>
                        </Stack>
                      </CardContent>
                    </Card>
                  ))}
                </Stack>
              )}
            </CardContent>
          </Card>
        </Grid>
      </Grid>

      {spaceLot && <ParkingSlotManager lot={spaceLot} onClose={() => setSpaceLot(null)} onSaved={loadParkingLots} />}
      <Dialog
        open={Boolean(editData)}
        onClose={() => setEditData(null)}
        fullWidth
        maxWidth="sm"
      >
        <DialogTitle>Edit Parking Lot</DialogTitle>

        {editData && (
          <DialogContent>
            <TextField
              name="lotName"
              label="Parking name"
              value={editData.lotName}
              onChange={handleEditChange}
              fullWidth
              sx={{ mt: 1, mb: 2 }}
            />

            <TextField
              name="address"
              label="Address"
              value={editData.address}
              onChange={handleEditChange}
              fullWidth
              sx={{ mb: 2 }}
            />

            <TextField
              name="totalSpaces"
              label="Total spaces"
              type="number"
              value={editData.totalSpaces}
              onChange={handleEditChange}
              inputProps={{ min: 1 }}
              fullWidth
            />
          </DialogContent>
        )}

        <DialogActions sx={{ p: 3 }}>
          <Button onClick={() => setEditData(null)}>
            Cancel
          </Button>

          <Button
            variant="contained"
            onClick={handleUpdate}
            disabled={isSubmitting}
          >
            Save Changes
          </Button>
        </DialogActions>
      </Dialog>
    </Box>
    </>
  );
}

export default ProviderDashboard;
