using System.Data.SqlTypes;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;
using SmartParking.API.Data;
using SmartParking.API.DTOs;
using SmartParking.API.Models;
using SmartParking.API.Services;

namespace SmartParking.API.Controllers;

[Route("api/[controller]")]
[ApiController]
[Authorize(Roles = AccountClaims.DriverOrProvider)]
[ResponseCache(NoStore = true, Location = ResponseCacheLocation.None)]
public sealed class ReservationsController(ApplicationDbContext context) : ControllerBase
{
    [HttpGet("user/{userId:int}")]
    public async Task<IActionResult> GetUserReservations(int userId, CancellationToken cancellationToken)
    {
        if (userId != User.AccountId())
            return Forbid();

        var reservations = await (
            from reservation in context.Reservations
            join assignment in context.VehicleAssignments on reservation.AssignmentId equals assignment.AssignmentId
            join vehicle in context.Vehicles on assignment.VehicleId equals vehicle.VehicleId
            join slot in context.ParkingSlots on reservation.SlotId equals slot.SlotId
            join lot in context.ParkingLots on slot.LotId equals lot.LotId
            where assignment.UserId == userId
            orderby reservation.StartTime descending
            select new
            {
                reservation.ReservationId,
                reservation.StartTime,
                reservation.EndTime,
                reservation.Status,
                assignment.AssignmentId,
                vehicle.VehicleId,
                vehicle.PlateNumber,
                vehicle.Model,
                slot.SlotId,
                slot.SlotNumber,
                lot.LotId,
                lot.LotName,
                lot.Address
            }).ToListAsync(cancellationToken);

        return Ok(reservations);
    }

    [HttpPost]
    public async Task<IActionResult> CreateReservation(CreateReservationRequest request, CancellationToken cancellationToken)
    {
        var start = request.StartTime!.Value.UtcDateTime;
        var end = request.EndTime!.Value.UtcDateTime;
        if (start < DateTime.UtcNow)
            return BadRequest(new { message = "Reservation cannot start in the past." });

        if (end <= start || end > SqlDateTime.MaxValue.Value ||
            new SqlDateTime(end) <= new SqlDateTime(start))
        {
            return BadRequest(new { message = "End time must be later than start time and within the supported range." });
        }

        start = DateTime.SpecifyKind(new SqlDateTime(start).Value, DateTimeKind.Utc);
        end = DateTime.SpecifyKind(new SqlDateTime(end).Value, DateTimeKind.Utc);

        var accountId = User.AccountId();
        if (!await context.VehicleAssignments.AnyAsync(assignment => assignment.AssignmentId == request.AssignmentId &&
            assignment.UserId == accountId, cancellationToken))
        {
            return NotFound(new { message = "Vehicle assignment was not found." });
        }

        await using var transaction = await context.Database.BeginTransactionAsync(cancellationToken);
        if (await context.LockParkingLot(request.LotId, cancellationToken) is null)
            return NotFound(new { message = "Parking lot was not found." });

        var availableSlot = await context.ParkingSlots
            .Where(slot => slot.LotId == request.LotId && slot.Status != "maintenance" && slot.Status != "out_of_service")
            .Where(slot => !context.Reservations.Any(reservation =>
                reservation.SlotId == slot.SlotId && reservation.Status != "cancelled" &&
                start < reservation.EndTime && end > reservation.StartTime))
            .OrderBy(slot => slot.SlotNumber)
            .FirstOrDefaultAsync(cancellationToken);

        if (availableSlot is null)
            return BadRequest(new { message = "No parking spaces are available for the selected time." });

        var reservation = new Reservation
        {
            AssignmentId = request.AssignmentId,
            SlotId = availableSlot.SlotId,
            StartTime = start,
            EndTime = end,
            Status = "confirmed"
        };
        context.Reservations.Add(reservation);
        await context.SaveChangesAsync(cancellationToken);
        await transaction.CommitAsync(cancellationToken);

        return Ok(new
        {
            message = "Reservation created successfully.",
            reservationId = reservation.ReservationId,
            slotId = availableSlot.SlotId,
            slotNumber = availableSlot.SlotNumber,
            reservation.StartTime,
            reservation.EndTime,
            reservation.Status
        });
    }
}
