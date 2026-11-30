using System.ComponentModel.DataAnnotations;

namespace SmartParking.API.DTOs;

public sealed class CreateVehicleRequest
{
    public int? UserId { get; set; }

    [Required, StringLength(20)]
    public string PlateNumber { get; set; } = "";

    [Required, StringLength(50)]
    public string Model { get; set; } = "";

    [Required, StringLength(30)]
    public string Color { get; set; } = "";
}
