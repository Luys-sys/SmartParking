using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Microsoft.Data.SqlClient;
using Microsoft.EntityFrameworkCore;
using SmartParking.API.Data;
using SmartParking.API.DTOs;
using SmartParking.API.Models;
using SmartParking.API.Services;

namespace SmartParking.API.Controllers;

[ApiController]
[Route("api/parkinglots/{lotId:int:min(1)}/slots")]
[Authorize(Roles = AccountClaims.DriverOrProvider)]
[ResponseCache(NoStore = true, Location = ResponseCacheLocation.None)]
public sealed class ParkingSlotsController(ApplicationDbContext context) : ControllerBase
{
    [HttpGet]
    public async Task<IActionResult> Get(int lotId, CancellationToken cancellationToken) =>
        Ok(await context.ParkingSlots.AsNoTracking().Where(slot => slot.LotId == lotId)
            .OrderBy(slot => slot.SlotNumber).Select(slot => new
            {
                slot.SlotId, slot.SlotNumber, slot.FloorLevel, slot.SlotType,
                bookable = slot.Status != "maintenance" && slot.Status != "out_of_service"
            }).ToListAsync(cancellationToken));

    [HttpPost]
    [Authorize(Roles = "provider")]
    public Task<IActionResult> Create(int lotId, SaveParkingSlotRequest request, CancellationToken cancellationToken) =>
        Save(lotId, null, request, cancellationToken);

    [HttpPut("{slotId:int:min(1)}")]
    [Authorize(Roles = "provider")]
    public Task<IActionResult> Update(int lotId, int slotId, SaveParkingSlotRequest request, CancellationToken cancellationToken) =>
        Save(lotId, slotId, request, cancellationToken);

    private async Task<IActionResult> Save(int lotId, int? slotId, SaveParkingSlotRequest request, CancellationToken cancellationToken)
    {
        await using var transaction = await context.Database.BeginTransactionAsync(cancellationToken);
        var lot = await context.LockParkingLot(lotId, cancellationToken);
        if (lot?.ProviderId != User.AccountId()) return NotFound();

        var slots = context.ParkingSlots.Where(slot => slot.LotId == lotId);
        var name = request.SlotNumber.TrimEnd();
        if (await slots.AnyAsync(slot => slot.SlotId != slotId && slot.SlotNumber == name, cancellationToken))
            return Conflict(new { message = "A space with that name already exists in this lot." });

        ParkingSlot slot;
        if (slotId is int id)
        {
            var existing = await slots.SingleOrDefaultAsync(slot => slot.SlotId == id, cancellationToken);
            if (existing is null) return NotFound();
            if (!request.Bookable && await context.Reservations.AnyAsync(reservation => reservation.SlotId == id &&
                    reservation.Status != "cancelled" && reservation.EndTime > DateTime.UtcNow, cancellationToken))
                return Conflict(new { message = "This space still has an active or future booking." });
            slot = existing;
        }
        else
        {
            var count = await slots.CountAsync(cancellationToken);
            if (count >= 1000) return BadRequest(new { message = "A lot can have at most 1000 spaces." });
            slot = new ParkingSlot { LotId = lotId };
            context.ParkingSlots.Add(slot);
            lot.TotalSpaces = count + 1;
        }

        slot.SlotNumber = name;
        slot.FloorLevel = request.FloorLevel;
        slot.SlotType = request.SlotType;
        if (!request.Bookable) slot.Status = "out_of_service";
        else if (slot.Status is "maintenance" or "out_of_service") slot.Status = "available";
        try
        {
            await context.SaveChangesAsync(cancellationToken);
            await transaction.CommitAsync(cancellationToken);
        }
        catch (DbUpdateException error) when (error.InnerException is SqlException { Number: 2601 or 2627 })
        {
            return Conflict(new { message = "A space with that name already exists in this lot." });
        }
        return Ok(new { slot.SlotId, slot.SlotNumber, slot.FloorLevel, slot.SlotType, request.Bookable });
    }
}
