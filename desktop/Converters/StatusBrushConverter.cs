using Avalonia.Data.Converters;
using Avalonia.Layout;
using SpecdeskDesk.ViewModels;

namespace SpecdeskDesk.Converters;

public static class StatusBrushConverter
{
    // these switch style classes; the colours live in the theme, so they follow a theme change
    public static readonly FuncValueConverter<string?, bool> IsDone = new(status => TaskStatus.Kind(status ?? "") == "done");
    public static readonly FuncValueConverter<string?, bool> IsBad = new(status => TaskStatus.Kind(status ?? "") == "bad");
    public static readonly FuncValueConverter<string?, bool> IsTodo = new(status => TaskStatus.Kind(status ?? "") == "todo");

    // chat bubbles: the user's on the right, the answers on the left
    public static readonly FuncValueConverter<bool, HorizontalAlignment> BubbleSide = new(isUser =>
        isUser ? HorizontalAlignment.Right : HorizontalAlignment.Left);
}
