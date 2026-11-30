using System.Globalization;
using System.IdentityModel.Tokens.Jwt;
using System.Security.Claims;

namespace SmartParking.API.Services;

internal static class AccountClaims
{
    internal const string DriverOrProvider = "driver,provider";

    internal static int AccountId(this ClaimsPrincipal principal) =>
        int.TryParse(principal.FindFirstValue(JwtRegisteredClaimNames.Sub), NumberStyles.None,
            CultureInfo.InvariantCulture, out var id) && id > 0 ? id : 0;
}
