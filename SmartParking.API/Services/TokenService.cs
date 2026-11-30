using System.Globalization;
using System.IdentityModel.Tokens.Jwt;
using System.Security.Claims;
using Microsoft.IdentityModel.Tokens;
using SmartParking.API.Models;

namespace SmartParking.API.Services;

public sealed class TokenService
{
    private readonly string _issuer;
    private readonly string _audience;
    private readonly int _expireMinutes;
    private readonly SymmetricSecurityKey _signingKey;

    public TokenService(IConfiguration configuration)
    {
        var settings = configuration.GetSection("Jwt");
        _issuer = settings["Issuer"] ?? "";
        _audience = settings["Audience"] ?? "";
        if (string.IsNullOrWhiteSpace(_issuer) || string.IsNullOrWhiteSpace(_audience) ||
            !int.TryParse(settings["ExpireMinutes"], out _expireMinutes) || _expireMinutes is < 1 or > 120)
        {
            throw new InvalidOperationException("Set the JWT issuer, audience and an expiry of 1–120 minutes.");
        }

        var secret = new byte[256];
        if (!Convert.TryFromBase64String(settings["SigningKey"] ?? "", secret, out var length) || length < 32)
        {
            throw new InvalidOperationException("Set Jwt__SigningKey to a fresh Base64 key of at least 32 random bytes.");
        }

        _signingKey = new SymmetricSecurityKey(secret[..length]);
    }

    public TokenValidationParameters ValidationParameters() => new()
    {
        ValidateIssuer = true,
        ValidIssuer = _issuer,
        ValidateAudience = true,
        ValidAudience = _audience,
        ValidateIssuerSigningKey = true,
        IssuerSigningKey = _signingKey,
        RequireSignedTokens = true,
        ValidAlgorithms = [SecurityAlgorithms.HmacSha256],
        ValidateLifetime = true,
        RequireExpirationTime = true,
        ClockSkew = TimeSpan.Zero,
        NameClaimType = JwtRegisteredClaimNames.Sub,
        RoleClaimType = "role"
    };

    public (string AccessToken, DateTime ExpiresAt) CreateToken(User user)
    {
        var now = DateTime.UtcNow;
        var expires = now.AddMinutes(_expireMinutes);
        Claim[] claims =
        [
            new Claim(JwtRegisteredClaimNames.Sub, user.UserId.ToString(CultureInfo.InvariantCulture)),
            new Claim("role", user.Role),
            new Claim(JwtRegisteredClaimNames.Jti, Guid.NewGuid().ToString("N"))
        ];
        var token = new JwtSecurityToken(_issuer, _audience, claims, now, expires,
            new SigningCredentials(_signingKey, SecurityAlgorithms.HmacSha256));

        return (new JwtSecurityTokenHandler().WriteToken(token), expires);
    }
}
