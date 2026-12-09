using Avalonia.Media.Imaging;

namespace SpecdeskDesk.Models;

// A screenshot waiting to be sent with the next chat message.
public sealed record Attachment(string Name, byte[] Data, Bitmap Thumb);