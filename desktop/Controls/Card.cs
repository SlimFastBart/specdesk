using Avalonia;
using Avalonia.Controls;
using Avalonia.Controls.Metadata;
using Avalonia.Controls.Primitives;

namespace SpecdeskDesk.Controls;

// The one surface of the app: a rounded panel with an optional title row (and actions at its right edge)
// and a body that scrolls when Scroll is set. Variants are style classes (zone, modal), so panels, drop
// zones and dialogs all share this structure instead of each repeating Border + ScrollViewer + margins.
[TemplatePart("PART_Header", typeof(Control))]
[TemplatePart("PART_Scroll", typeof(ScrollViewer))]
public class Card : ContentControl
{
    public static readonly StyledProperty<string?> TitleProperty = AvaloniaProperty.Register<Card, string?>(nameof(Title));
    public static readonly StyledProperty<object?> ActionsProperty = AvaloniaProperty.Register<Card, object?>(nameof(Actions));
    public static readonly StyledProperty<bool> ScrollProperty = AvaloniaProperty.Register<Card, bool>(nameof(Scroll));

    private Control? _header;
    private ScrollViewer? _scroll;

    public string? Title { get => GetValue(TitleProperty); set => SetValue(TitleProperty, value); }
    public object? Actions { get => GetValue(ActionsProperty); set => SetValue(ActionsProperty, value); }
    public bool Scroll { get => GetValue(ScrollProperty); set => SetValue(ScrollProperty, value); }

    protected override void OnApplyTemplate(TemplateAppliedEventArgs e)
    {
        base.OnApplyTemplate(e);
        _header = e.NameScope.Find<Control>("PART_Header");
        _scroll = e.NameScope.Find<ScrollViewer>("PART_Scroll");
        Refresh();
    }

    protected override void OnPropertyChanged(AvaloniaPropertyChangedEventArgs change)
    {
        base.OnPropertyChanged(change);
        if (change.Property == TitleProperty || change.Property == ActionsProperty
            || change.Property == ScrollProperty || change.Property == PaddingProperty)
            Refresh();
    }

    private void Refresh()
    {
        if (_header is not null) _header.IsVisible = Title is not null || Actions is not null;
        if (_scroll is null) return;
        _scroll.VerticalScrollBarVisibility = Scroll ? ScrollBarVisibility.Auto : ScrollBarVisibility.Disabled;
        // the scroll bar sits 2 px from the card edge while the content keeps the card's padding
        var reach = System.Math.Max(0, Padding.Right - 2);
        _scroll.Margin = new Thickness(0, 0, -reach, 0);
        _scroll.Padding = new Thickness(0, 0, reach, 0);
    }
}