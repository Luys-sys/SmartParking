using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Microsoft.Data.SqlClient;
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
public sealed class VehiclesController(ApplicationDbContext context) : ControllerBase
{
    [HttpGet("user/{userId:int}")]
    public async Task<IActionResult> GetUserVehicles(int userId, CancellationToken cancellationToken)
    {
        if (userId != User.AccountId())
            return Forbid();

        var vehicles = await (
            from assignment in context.VehicleAssignments
            join vehicle in context.Vehicles on assignment.VehicleId equals vehicle.VehicleId
            where assignment.UserId == userId
            orderby assignment.AssignedAt descending
            select new
            {
                assignment.AssignmentId,
                vehicle.VehicleId,
                vehicle.PlateNumber,
                vehicle.Model,
                vehicle.Color,
                assignment.AssignedAt
            }).ToListAsync(cancellationToken);

        return Ok(vehicles);
    }

    [HttpPost]
    public async Task<IActionResult> CreateVehicle(CreateVehicleRequest request, CancellationToken cancellationToken)
    {
        var accountId = User.AccountId();
        if (request.UserId is int userId && userId != accountId)
            return Forbid();

        var plate = request.PlateNumber.Trim().ToUpperInvariant();
        if (plate.Length > 20 || plate.Any(char.IsControl))
            return BadRequest(new { message = "Invalid plate number." });

        // A submitted plate is not proof of ownership. Keep existing associations without granting new ones.
        if (await context.Vehicles.AnyAsync(vehicle => vehicle.PlateNumber.ToUpper() == plate, cancellationToken))
            return VehicleUnavailable();

        await using var transaction = await context.Database.BeginTransactionAsync(cancellationToken);
        var vehicle = new Vehicle { PlateNumber = plate, Model = request.Model.Trim(), Color = request.Color.Trim() };
        var assignment = new VehicleAssignment { UserId = accountId, AssignedAt = DateTime.UtcNow };
        try
        {
            context.Vehicles.Add(vehicle);
            await context.SaveChangesAsync(cancellationToken);
            assignment.VehicleId = vehicle.VehicleId;
            context.VehicleAssignments.Add(assignment);
            await context.SaveChangesAsync(cancellationToken);
            await transaction.CommitAsync(cancellationToken);
        }
        catch (DbUpdateException error) when (error.InnerException is SqlException { Number: 2601 or 2627 })
        {
            return VehicleUnavailable();
        }

        return Ok(new
        {
            message = "Vehicle added and assigned successfully.",
            assignmentId = assignment.AssignmentId,
            vehicleId = vehicle.VehicleId,
            vehicle.PlateNumber,
            vehicle.Model,
            vehicle.Color
        });
    }

    private BadRequestObjectResult VehicleUnavailable() =>
        BadRequest(new { message = "Vehicle could not be assigned." });
}
