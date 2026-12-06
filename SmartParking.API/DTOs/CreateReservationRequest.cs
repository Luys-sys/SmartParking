using System.ComponentModel.DataAnnotations;

namespace SmartParking.API.DTOs;

public sealed class CreateReservationRequest
{
    [Range(1, int.MaxValue)]
    public int AssignmentId { get; set; }

    [Range(1, int.MaxValue)]
    public int LotId { get; set; }

    [Range(1, int.MaxValue)]
    public int? SlotId { get; set; }

    [Required]
    public DateTimeOffset? StartTime { get; set; }

    [Required]
    public DateTimeOffset? EndTime { get; set; }
}
