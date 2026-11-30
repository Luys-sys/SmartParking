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
[Route("api/[controller]")]
public sealed class ParkingLotsController(ApplicationDbContext context) : ControllerBase
{
    [HttpGet]
    public async Task<IActionResult> GetParkingLots(CancellationToken cancellationToken) =>
        Ok(await context.ParkingLots.AsNoTracking().OrderByDescending(lot => lot.LotId)
            .ToListAsync(cancellationToken));

    [HttpGet("provider/{providerId:int}")]
    [Authorize(Roles = "provider")]
    public async Task<IActionResult> GetProviderParkingLots(int providerId, CancellationToken cancellationToken)
    {
        if (providerId != User.AccountId())
            return Forbid();

        return Ok(await context.ParkingLots.AsNoTracking().Where(lot => lot.ProviderId == providerId)
            .OrderByDescending(lot => lot.LotId).ToListAsync(cancellationToken));
    }

    [HttpPost]
    [Authorize(Roles = "provider")]
    public async Task<IActionResult> CreateParkingLot(SaveParkingLotRequest request, CancellationToken cancellationToken)
    {
        var accountId = User.AccountId();
        if (request.ProviderId is int providerId && providerId != accountId)
            return Forbid();

        var parkingLot = new ParkingLot { ProviderId = accountId };
        ApplyRequest(parkingLot, request);

        await using var transaction = await context.Database.BeginTransactionAsync(cancellationToken);
        context.ParkingLots.Add(parkingLot);
        await context.SaveChangesAsync(cancellationToken);
        AddSlots(parkingLot.LotId, [], request.TotalSpaces);
        await context.SaveChangesAsync(cancellationToken);
        await transaction.CommitAsync(cancellationToken);

        return Ok(new
        {
            message = "Parking lot and slots created successfully.",
            parkingLot,
            createdSlots = request.TotalSpaces
        });
    }

    [HttpPut("{id:int}")]
    [Authorize(Roles = "provider")]
    public async Task<IActionResult> UpdateParkingLot(int id, SaveParkingLotRequest request,
        CancellationToken cancellationToken)
    {
        var accountId = User.AccountId();
        if (request.ProviderId is int providerId && providerId != accountId)
            return Forbid();

        await using var transaction = await context.Database.BeginTransactionAsync(cancellationToken);
        var parkingLot = await context.LockParkingLot(id, cancellationToken);
        if (parkingLot?.ProviderId != accountId)
            return NotFound(new { message = "Parking lot not found." });

        var slots = await context.ParkingSlots.Where(slot => slot.LotId == id).OrderBy(slot => slot.SlotId)
            .ToListAsync(cancellationToken);
        if (request.TotalSpaces > slots.Count)
            AddSlots(id, slots, request.TotalSpaces - slots.Count);
        else if (request.TotalSpaces < slots.Count)
            context.ParkingSlots.RemoveRange(slots.Skip(request.TotalSpaces));
        ApplyRequest(parkingLot, request);

        try
        {
            await context.SaveChangesAsync(cancellationToken);
            await transaction.CommitAsync(cancellationToken);
        }
        catch (DbUpdateException error) when (error.InnerException is SqlException { Number: 547 })
        {
            return Conflict(new { message = "The slots being removed have reservation or session history." });
        }

        return Ok(parkingLot);
    }

    [HttpDelete("{id:int}")]
    [Authorize(Roles = "provider")]
    public async Task<IActionResult> DeleteParkingLot(int id, [FromQuery] int? providerId,
        CancellationToken cancellationToken)
    {
        var accountId = User.AccountId();
        if (providerId.HasValue && providerId != accountId)
            return Forbid();

        await using var transaction = await context.Database.BeginTransactionAsync(cancellationToken);
        var parkingLot = await context.LockParkingLot(id, cancellationToken);
        if (parkingLot?.ProviderId != accountId)
            return NotFound(new { message = "Parking lot not found." });

        try
        {
            var slots = await context.ParkingSlots.Where(slot => slot.LotId == id).ToListAsync(cancellationToken);
            context.ParkingSlots.RemoveRange(slots);
            await context.SaveChangesAsync(cancellationToken);
            context.ParkingLots.Remove(parkingLot);
            await context.SaveChangesAsync(cancellationToken);
            await transaction.CommitAsync(cancellationToken);
        }
        catch (DbUpdateException error) when (error.InnerException is SqlException { Number: 547 })
        {
            return Conflict(new { message = "Parking lot has reservation or session history." });
        }

        return NoContent();
    }

    private static void ApplyRequest(ParkingLot parkingLot, SaveParkingLotRequest request)
    {
        parkingLot.LotName = request.LotName.Trim();
        parkingLot.Address = request.Address.Trim();
        parkingLot.TotalSpaces = request.TotalSpaces;
    }

    private void AddSlots(int lotId, IReadOnlyCollection<ParkingSlot> existingSlots, int count)
    {
        var names = existingSlots.Select(slot => slot.SlotNumber).ToHashSet(StringComparer.OrdinalIgnoreCase);
        for (var next = 1; count > 0; next++)
        {
            var name = $"A{next}";
            if (!names.Add(name))
                continue;

            context.ParkingSlots.Add(new ParkingSlot
            {
                LotId = lotId,
                SlotNumber = name,
                FloorLevel = 1,
                SlotType = "standard",
                Status = "available"
            });
            count--;
        }
    }
}
