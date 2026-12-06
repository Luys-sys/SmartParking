using System.ComponentModel.DataAnnotations;

namespace SmartParking.API.DTOs;

public sealed class SaveParkingSlotRequest
{
    [Required, RegularExpression(@"[A-Za-z0-9][A-Za-z0-9 _-]{0,9}")]
    public string SlotNumber { get; set; } = string.Empty;

    [Range(-100, 100)]
    public int FloorLevel { get; set; } = 1;

    [Required, RegularExpression("standard|disabled|electric|vip")]
    public string SlotType { get; set; } = "standard";

    public bool Bookable { get; set; } = true;
}
