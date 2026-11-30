using Microsoft.EntityFrameworkCore;
using SmartParking.API.Models;

namespace SmartParking.API.Data;

public class ApplicationDbContext(DbContextOptions<ApplicationDbContext> options) : DbContext(options)
{
    public DbSet<User> Users => Set<User>();
    public DbSet<ParkingLot> ParkingLots => Set<ParkingLot>();
    public DbSet<Vehicle> Vehicles => Set<Vehicle>();
    public DbSet<VehicleAssignment> VehicleAssignments => Set<VehicleAssignment>();
    public DbSet<ParkingSlot> ParkingSlots => Set<ParkingSlot>();
    public DbSet<Reservation> Reservations => Set<Reservation>();

    // Call inside a transaction. Every reservation and inventory mutation takes the same lot lock.
    public Task<ParkingLot?> LockParkingLot(int id, CancellationToken cancellationToken) =>
        ParkingLots.FromSqlInterpolated(
            $"SELECT * FROM dbo.ParkingLot WITH (UPDLOCK, HOLDLOCK) WHERE lot_id = {id}")
            .SingleOrDefaultAsync(cancellationToken);

    protected override void OnModelCreating(ModelBuilder modelBuilder)
    {
        var reservations = modelBuilder.Entity<Reservation>();
        reservations.Property(reservation => reservation.StartTime)
            .HasConversion(value => value, value => DateTime.SpecifyKind(value, DateTimeKind.Utc));
        reservations.Property(reservation => reservation.EndTime)
            .HasConversion(value => value, value => DateTime.SpecifyKind(value, DateTimeKind.Utc));
    }
}
