using System.ComponentModel.DataAnnotations;

namespace SmartParking.API.DTOs;

public sealed class LoginRequest
{
    [Required, StringLength(100), EmailAddress]
    public string Email { get; set; } = "";

    [Required, StringLength(72)]
    public string Password { get; set; } = "";
}
