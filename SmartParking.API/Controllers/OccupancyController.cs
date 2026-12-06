using System.Data.Common;
using System.Text.Json;
using System.Text.Json.Serialization;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;
using SmartParking.API.Data;
using SmartParking.API.DTOs;

namespace SmartParking.API.Controllers;

[ApiController]
[AllowAnonymous]
[Route("api/occupancy")]
[ResponseCache(NoStore = true, Location = ResponseCacheLocation.None)]
public sealed class OccupancyController(
    IConfiguration configuration,
    IHostEnvironment environment,
    ApplicationDbContext context) : ControllerBase
{
    private static readonly JsonSerializerOptions SnapshotJson = new()
    {
        PropertyNamingPolicy = JsonNamingPolicy.CamelCase,
        UnmappedMemberHandling = JsonUnmappedMemberHandling.Disallow,
        MaxDepth = 12
    };

    [HttpGet]
    public async Task<IActionResult> Get(int? lotId, CancellationToken cancellationToken)
    {
        if (lotId.HasValue && lotId <= 0)
            return BadRequest();
        var observations = await ReadAsync(lotId, cancellationToken);
        if (observations is null)
            return Unavailable();
        return Ok(observations);
    }

    [HttpGet("geojson")]
    public async Task<IActionResult> GetGeoJson(int? lotId, CancellationToken cancellationToken)
    {
        if (lotId.HasValue && lotId <= 0)
            return BadRequest();
        var observations = await ReadAsync(lotId, cancellationToken);
        if (observations is null)
            return Unavailable();

        var features = observations.Where(o => o.Location is not null).Select(o => new
        {
            type = "Feature",
            geometry = new { type = "Point", coordinates = new[] { o.Location!.Longitude, o.Location.Latitude } },
            properties = new
            {
                o.CameraId, o.LotId, o.SlotId, o.Occupancy, o.ConnectionStatus, o.ProcessingStatus,
                o.ObservedAt, o.PublishedAt, o.ExpiresAt, o.Freshness, o.SourceMode,
                o.FrameId, coordinateKind = o.Location!.Kind ?? "unspecified"
            }
        });

        return new JsonResult(new { type = "FeatureCollection", features })
        {
            ContentType = "application/geo+json"
        };
    }

    private ObjectResult Unavailable() =>
        Problem(statusCode: StatusCodes.Status503ServiceUnavailable,
            title: "Physical occupancy is temporarily unavailable.");

    private async Task<OccupancyObservation[]?> ReadAsync(int? lotId, CancellationToken cancellationToken)
    {
        try
        {
            var path = Path.GetFullPath(configuration["Occupancy:SnapshotPath"] ??
                "../work/s5/public/occupancy.json", environment.ContentRootPath);
            await using var snapshot = new FileStream(path, FileMode.Open, FileAccess.Read,
                FileShare.Read | FileShare.Delete, 4096, useAsync: true);
            if (snapshot.Length is <= 0 or > 2_000_000)
                return null;
            var data = await JsonSerializer.DeserializeAsync<OccupancyObservation?[]>(
                snapshot, SnapshotJson, cancellationToken);
            var now = DateTimeOffset.UtcNow;
            if (data is not { Length: > 0 and <= 500 } ||
                data.Any(row => row is null || !row.IsValid(now)))
                return null;

            var rows = data.Select(row => row!).ToArray();
            var first = rows[0];
            if (rows.Any(row => row.LotId != first.LotId || row.CameraId != first.CameraId ||
                                row.PublishedAt != first.PublishedAt || row.FrameSize != first.FrameSize ||
                                row.FrameId != first.FrameId || row.ObservedAt != first.ObservedAt) ||
                rows.Select(row => row.SlotId).Distinct().Count() != rows.Length)
                return null;
            if (lotId.HasValue && lotId != first.LotId)
                return [];

            var ids = rows.Select(row => row.SlotId).ToArray();
            var inventory = await context.ParkingSlots.AsNoTracking()
                .Where(slot => slot.LotId == first.LotId && ids.Contains(slot.SlotId))
                .Select(slot => slot.SlotId)
                .ToListAsync(cancellationToken);
            var known = inventory.ToHashSet();
            var maxAge = Math.Clamp(configuration.GetValue("Occupancy:MaxAgeSeconds", 45), 2, 1800);
            var responseTime = DateTimeOffset.UtcNow;
            return rows.Where(row => known.Contains(row.SlotId))
                .Select(row => row.AtTime(responseTime, TimeSpan.FromSeconds(maxAge))).ToArray();
        }
        catch (Exception error) when (error is IOException or UnauthorizedAccessException or JsonException or DbException
            or ArgumentException or NotSupportedException)
        {
            return null;
        }
    }
}
