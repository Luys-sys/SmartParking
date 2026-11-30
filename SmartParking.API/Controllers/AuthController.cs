using System.Security.Cryptography;
using System.Text;
using BCrypt.Net;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;
using Microsoft.AspNetCore.RateLimiting;
using Microsoft.Data.SqlClient;
using Microsoft.EntityFrameworkCore;
using SmartParking.API.Data;
using SmartParking.API.DTOs;
using SmartParking.API.Models;
using SmartParking.API.Services;

namespace SmartParking.API.Controllers;

[ApiController]
[Route("api/[controller]")]
[AllowAnonymous]
[EnableRateLimiting("credentials")]
[RequestSizeLimit(8192)]
[ResponseCache(NoStore = true, Location = ResponseCacheLocation.None)]
public sealed class AuthController(ApplicationDbContext context, TokenService tokens) : ControllerBase
{
    private static readonly string UnknownAccountHash =
        BCrypt.Net.BCrypt.HashPassword(Convert.ToBase64String(RandomNumberGenerator.GetBytes(32)));

    [HttpPost("register")]
    public async Task<IActionResult> Register(RegisterRequest request, CancellationToken cancellationToken)
    {
        if (Encoding.UTF8.GetByteCount(request.Password) > 72)
            return BadRequest(new { message = "Password can contain at most 72 UTF-8 bytes." });

        var email = request.Email.Trim().ToLowerInvariant();
        if (await context.Users.AnyAsync(user => user.Email.ToLower() == email, cancellationToken))
            return DuplicateAccount();

        var user = new User
        {
            FullName = request.FullName.Trim(),
            Email = email,
            Phone = request.Phone?.Trim(),
            PasswordHash = BCrypt.Net.BCrypt.HashPassword(request.Password),
            Role = request.Role,
            CreatedAt = DateTime.UtcNow
        };

        context.Users.Add(user);
        try
        {
            await context.SaveChangesAsync(cancellationToken);
        }
        catch (DbUpdateException error) when (error.InnerException is SqlException { Number: 2601 or 2627 })
        {
            return DuplicateAccount();
        }

        return Ok(new { message = "Account created successfully.", user = Account(user) });
    }

    [HttpPost("login")]
    public async Task<IActionResult> Login(LoginRequest request, CancellationToken cancellationToken)
    {
        if (Encoding.UTF8.GetByteCount(request.Password) > 72)
            return InvalidCredentials();

        var email = request.Email.Trim().ToLowerInvariant();
        var user = await context.Users.AsNoTracking()
            .FirstOrDefaultAsync(account => account.Email.ToLower() == email, cancellationToken);
        bool passwordIsValid;
        try
        {
            passwordIsValid = BCrypt.Net.BCrypt.Verify(request.Password, user?.PasswordHash ?? UnknownAccountHash);
        }
        catch (SaltParseException)
        {
            return InvalidCredentials();
        }

        if (user is null || !passwordIsValid || user.Role is not ("driver" or "provider" or "admin"))
            return InvalidCredentials();

        var (accessToken, expiresAt) = tokens.CreateToken(user);
        return Ok(new { message = "Login successful.", user = Account(user), accessToken, expiresAt });
    }

    private static object Account(User user) => new { user.UserId, user.FullName, user.Email, user.Role };

    private BadRequestObjectResult DuplicateAccount() =>
        BadRequest(new { message = "An account could not be created with that email." });

    private UnauthorizedObjectResult InvalidCredentials() =>
        Unauthorized(new { message = "Invalid email or password." });
}
