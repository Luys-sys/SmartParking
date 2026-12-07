using System.Buffers.Binary;
using System.Text.RegularExpressions;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Microsoft.EntityFrameworkCore;
using SmartParking.API.Data;
using SmartParking.API.Services;

namespace SmartParking.API.Controllers;

[ApiController]
[Route("api/local-preview/{lotId:int:min(1)}")]
[Authorize(Roles = "provider")]
[ResponseCache(NoStore = true, Location = ResponseCacheLocation.None)]
public sealed class LocalPreviewController(LocalPreview preview, IHttpClientFactory clients, ApplicationDbContext context)
    : ControllerBase
{
    [HttpGet("{frameId}")]
    public async Task<IActionResult> Get(int lotId, string frameId, CancellationToken cancellationToken)
    {
        if (!preview.IsLocalRequest(HttpContext) || !Regex.IsMatch(frameId, @"\A[0-9a-f]{32}\z"))
            return NotFound();
        var accountId = User.AccountId();
        if (!await context.ParkingLots.AnyAsync(lot => lot.LotId == lotId && lot.ProviderId == accountId, cancellationToken))
            return NotFound();

        using var client = clients.CreateClient("local-preview");
        var packet = await preview.ReadAsync(client, cancellationToken);
        if (packet is null || packet.LotId != lotId)
            return StatusCode(StatusCodes.Status503ServiceUnavailable);
        if (packet.FrameId != frameId)
            return Conflict();
        if (packet.Spaces is not { Length: > 0 and <= 500 } ||
            packet.Spaces.Any(space => space is null || space.Occupancy is not ("free" or "occupied" or "unknown")) ||
            packet.Spaces.Select(space => space.SlotId).Distinct().Count() != packet.Spaces.Length ||
            !IsPng(packet.Png) || packet.Vehicles < 0 || packet.FaceMasks < 0 || packet.PlateMasks < 0 || packet.FixedMasks < 0)
            return StatusCode(StatusCodes.Status503ServiceUnavailable);

        var ids = packet.Spaces.Select(space => space.SlotId).ToArray();
        var names = await context.ParkingSlots.AsNoTracking()
            .Where(slot => slot.LotId == lotId && ids.Contains(slot.SlotId))
            .ToDictionaryAsync(slot => slot.SlotId, slot => slot.SlotNumber, cancellationToken);
        var now = DateTimeOffset.UtcNow;
        if (ids.Length != names.Count || packet.CapturedAt > packet.PublishedAt || packet.PublishedAt > now.AddSeconds(2) ||
            now >= packet.ExpiresAt || now - packet.PublishedAt >= TimeSpan.FromSeconds(25))
            return StatusCode(StatusCodes.Status503ServiceUnavailable);

        return Ok(new
        {
            packet.FrameId, packet.CapturedAt, packet.PublishedAt, packet.ExpiresAt,
            packet.Png, packet.Vehicles, packet.FaceMasks, packet.PlateMasks, packet.FixedMasks,
            spaces = packet.Spaces.Select(space => new { space.SlotId, space.Occupancy, name = names[space.SlotId] })
        });
    }

    private static bool IsPng(byte[]? png) =>
        png is { Length: >= 24 and <= 1_500_000 } &&
        png.AsSpan(0, 8).SequenceEqual(new byte[] { 137, 80, 78, 71, 13, 10, 26, 10 }) &&
        png.AsSpan(12, 4).SequenceEqual("IHDR"u8) &&
        BinaryPrimitives.ReadUInt32BigEndian(png.AsSpan(16, 4)) is >= 1 and <= 900 &&
        BinaryPrimitives.ReadUInt32BigEndian(png.AsSpan(20, 4)) is >= 1 and <= 640;
}
