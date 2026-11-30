using System.ComponentModel.DataAnnotations;

namespace SmartParking.API.DTOs;

public sealed class SaveParkingLotRequest
{
    public int? ProviderId { get; set; }

    [Required, StringLength(100)]
    public string LotName { get; set; } = "";

    [Required, StringLength(150)]
    public string Address { get; set; } = "";

    [Range(1, 1000)]
    public int TotalSpaces { get; set; }
}
