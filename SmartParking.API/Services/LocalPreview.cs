using System.Net;
using System.Net.Http.Headers;
using System.Text.Json;
using System.Text.RegularExpressions;

namespace SmartParking.API.Services;

public sealed class LocalPreview(IConfiguration configuration)
{
    private readonly string? bridgeToken = configuration["LocalPreview:BridgeToken"];
    public bool Enabled { get; } = configuration.GetValue<bool>("LocalPreview:Enabled");
    public int ApiPort { get; } = configuration.GetValue("LocalPreview:ApiPort", 5015);
    public int PreviewPort { get; } = configuration.GetValue("LocalPreview:Port", 5017);
    public int EdgePort { get; } = configuration.GetValue("LocalPreview:EdgePort", 8877);
    public const string BrowserOrigin = "http://localhost:5173";

    public void Validate()
    {
        if (ApiPort is < 1024 or > 65535 || PreviewPort is < 1024 or > 65535 || EdgePort is < 1024 or > 65535 ||
            ApiPort == PreviewPort || ApiPort == EdgePort || PreviewPort == EdgePort ||
            bridgeToken is null || !Regex.IsMatch(bridgeToken, @"\A[A-Za-z0-9_-]{43}\z"))
            throw new InvalidOperationException("Invalid local preview configuration.");
    }

    public bool IsLocalRequest(HttpContext context) =>
        Enabled && context.Connection.LocalPort == PreviewPort &&
        IsLoopback(context.Connection.LocalIpAddress) && IsLoopback(context.Connection.RemoteIpAddress) &&
        context.Request.Host == new HostString("localhost", PreviewPort) &&
        context.Request.Headers.Origin == BrowserOrigin && context.Request.Headers["X-Parking-Preview"] == "1" &&
        !context.Request.Headers.Keys.Any(key => key.Equals("Forwarded", StringComparison.OrdinalIgnoreCase) ||
            key.StartsWith("X-Forwarded-", StringComparison.OrdinalIgnoreCase));

    private static bool IsLoopback(IPAddress? address) => address is not null && IPAddress.IsLoopback(address);

    public async Task<PreviewPacket?> ReadAsync(HttpClient client, CancellationToken cancellationToken)
    {
        using var request = new HttpRequestMessage(HttpMethod.Get, $"http://127.0.0.1:{EdgePort}/snapshot");
        request.Headers.Authorization = new AuthenticationHeaderValue("Bearer", bridgeToken);
        try
        {
            using var response = await client.SendAsync(request, cancellationToken);
            if (!response.IsSuccessStatusCode)
                return null;
            return await response.Content.ReadFromJsonAsync<PreviewPacket>(cancellationToken);
        }
        catch (Exception exception) when (exception is HttpRequestException or JsonException or NotSupportedException ||
            (exception is OperationCanceledException && !cancellationToken.IsCancellationRequested))
        {
            return null;
        }
    }
}

public sealed record PreviewPacket(int LotId, string FrameId, DateTimeOffset CapturedAt,
    DateTimeOffset PublishedAt, DateTimeOffset ExpiresAt, PreviewSpace[] Spaces, byte[] Png,
    int Vehicles, int FaceMasks, int PlateMasks, int FixedMasks);

public sealed record PreviewSpace(int SlotId, string Occupancy);
