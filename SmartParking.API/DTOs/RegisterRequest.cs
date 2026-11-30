using System.ComponentModel.DataAnnotations;

namespace SmartParking.API.DTOs;

public sealed class RegisterRequest
{
    [Required, StringLength(100)]
    public string FullName { get; set; } = "";

    [Required, StringLength(100), EmailAddress]
    public string Email { get; set; } = "";

    [StringLength(20)]
    public string? Phone { get; set; }

    [Required, StringLength(72, MinimumLength = 8)]
    public string Password { get; set; } = "";

    [Required, RegularExpression("driver|provider", ErrorMessage = "Role must be driver or provider.")]
    public string Role { get; set; } = "driver";
}
