using System.Text.RegularExpressions;
using System.Text.Json.Serialization;

namespace SmartParking.API.DTOs;

public sealed record OccupancyObservation
{
    public required int SchemaVersion { get; init; }
    public required string CameraId { get; init; }
    public required int LotId { get; init; }
    public required int SlotId { get; init; }
    public required int[][] PixelPolygon { get; init; }
    public required OccupancyFrameSize FrameSize { get; init; }
    public required OccupancyVehicleSpace VehicleSpace { get; init; }
    public required OccupancyLocation? Location { get; init; }
    public required string Occupancy { get; init; }
    public required double? Confidence { get; init; }
    public required DateTimeOffset? ObservedAt { get; init; }
    [JsonIgnore(Condition = JsonIgnoreCondition.WhenWritingNull)]
    public string? FrameId { get; init; }
    public required DateTimeOffset PublishedAt { get; init; }
    public required DateTimeOffset? ExpiresAt { get; init; }
    public required string Freshness { get; init; }
    public required string ProcessingStatus { get; init; }
    public required string ConnectionStatus { get; init; }
    public required string SourceMode { get; init; }

    public bool IsValid(DateTimeOffset now) =>
        SchemaVersion == 1 && LotId > 0 && SlotId > 0 &&
        CameraId is not null && Regex.IsMatch(CameraId, @"\A[A-Za-z0-9_-]{1,48}\z") &&
        FrameSize is { Width: >= 16 and <= 8192, Height: >= 16 and <= 8192 } &&
        PixelPolygon is { Length: >= 3 and <= 16 } &&
        PixelPolygon.All(p => p is { Length: 2 } && p[0] >= 0 && p[0] < FrameSize.Width &&
                              p[1] >= 0 && p[1] < FrameSize.Height) && IsConvex(PixelPolygon) &&
        VehicleSpace is { WidthM: >= 0.1 and <= 30, LengthM: >= 0.1 and <= 40,
            Type: "standard" or "disabled" or "electric" or "vip" } &&
        (Location is null or { Longitude: >= -180 and <= 180, Latitude: >= -90 and <= 90,
            Kind: null or "illustrative" or "surveyed" }) &&
        (FrameId is null || (ObservedAt.HasValue && Regex.IsMatch(FrameId, @"\A[0-9a-f]{32}\z"))) &&
        Occupancy is ("free" or "occupied" or "unknown") &&
        (Occupancy == "occupied" ? Confidence is >= 0 and <= 1 : Confidence is null) &&
        (Occupancy == "unknown" ||
         (ProcessingStatus == "ok" && Freshness == "fresh" && ConnectionStatus == "connected")) &&
        PublishedAt > DateTimeOffset.UnixEpoch && PublishedAt <= now.AddSeconds(5) &&
        (Freshness == "unavailable"
            ? ObservedAt is null && ExpiresAt is null
            : ObservedAt is { } observed && observed <= PublishedAt &&
              ExpiresAt is { } expires && expires > observed && expires - observed <= TimeSpan.FromMinutes(30)) &&
        Freshness is ("fresh" or "stale" or "unavailable") &&
        ProcessingStatus is ("waiting" or "ok" or "invalid_frame" or "privacy_error" or
            "inference_error" or "disconnected" or "stale") &&
        ConnectionStatus is ("connecting" or "connected" or "reconnecting") &&
        SourceMode is ("rtsp" or "rtsp_replay" or "video");

    private static bool IsConvex(int[][] points)
    {
        // Every directed edge must leave all other points strictly on the same side.
        int orientation = 0;
        for (var i = 0; i < points.Length; i++)
        {
            var a = points[i];
            var b = points[(i + 1) % points.Length];
            for (var offset = 2; offset < points.Length; offset++)
            {
                var c = points[(i + offset) % points.Length];
                var sign = Math.Sign((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]));
                if (sign == 0 || (orientation != 0 && orientation != sign)) return false;
                orientation = sign;
            }
        }
        return true;
    }

    public OccupancyObservation AtTime(DateTimeOffset now, TimeSpan maximumPublicationAge)
    {
        var publisherStale = now - PublishedAt >= maximumPublicationAge;
        if (!publisherStale && !(ExpiresAt is { } expires && now >= expires))
            return this;

        return this with
        {
            Occupancy = "unknown",
            Confidence = null,
            Freshness = ObservedAt is null ? "unavailable" : "stale",
            ProcessingStatus = "stale",
            ConnectionStatus = publisherStale ? "unknown" : ConnectionStatus
        };
    }
}

public sealed record OccupancyFrameSize
{
    public required int Width { get; init; }
    public required int Height { get; init; }
}

public sealed record OccupancyVehicleSpace
{
    public required double WidthM { get; init; }
    public required double LengthM { get; init; }
    public required string Type { get; init; }
}

public sealed record OccupancyLocation
{
    public required double Longitude { get; init; }
    public required double Latitude { get; init; }
    [JsonIgnore(Condition = JsonIgnoreCondition.WhenWritingNull)]
    public string? Kind { get; init; }
}
