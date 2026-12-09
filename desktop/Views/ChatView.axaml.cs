using System.IO;
using System.Linq;
using Avalonia.Controls;
using Avalonia.Input;
using Avalonia.Platform.Storage;
using Avalonia.Threading;
using SpecdeskDesk.Models;
using SpecdeskDesk.ViewModels;

namespace SpecdeskDesk.Views;

public partial class ChatView : UserControl
{
    // A narrow window puts the spec draft under the conversation instead of beside it.
    private void Arrange(double width)
    {
        var narrow = width < 1000;
        Grid.SetColumn(DraftPanel, narrow ? 1 : 2);
        Grid.SetColumnSpan(DraftPanel, narrow ? 2 : 1);
        Grid.SetRow(DraftPanel, narrow ? 1 : 0);
        Grid.SetRowSpan(ChatCard, narrow ? 1 : 2);
        Grid.SetColumnSpan(ChatCard, narrow ? 2 : 1);
        DraftPanel.Width = narrow ? double.NaN : 340;
        DraftPanel.Height = narrow ? 280 : double.NaN;
        DraftPanel.Margin = narrow ? new Avalonia.Thickness(14, 14, 0, 0) : new Avalonia.Thickness(14, 0, 0, 0);
    }

    // Ctrl+V with a picture on the clipboard (for example after Win+Shift+S) adds it to the message.
    private async void InputBox_KeyDown(object? sender, KeyEventArgs e)
    {
        if (e.Key != Key.V || !e.KeyModifiers.HasFlag(KeyModifiers.Control)) return;
        if (DataContext is not ChatViewModel vm || TopLevel.GetTopLevel(this)?.Clipboard is not { } clipboard) return;
        using var data = await clipboard.TryGetDataAsync();
        var picture = data is null ? null : await data.TryGetBitmapAsync();
        if (picture is null) return; // plain text: the box pastes it as usual
        e.Handled = true;
        using var stream = new MemoryStream();
        picture.Save(stream);
        if (!vm.AddAttachment($"pasted-{vm.Attachments.Count + 1}.png", stream.ToArray()))
            vm.Status = $"A screenshot could not be added (up to {ChatViewModel.MaxAttachments}, 5 MB each).";
    }

    private async void Attach_Click(object? sender, Avalonia.Interactivity.RoutedEventArgs e)
    {
        if (DataContext is not ChatViewModel vm || TopLevel.GetTopLevel(this) is not { } top) return;
        var files = await top.StorageProvider.OpenFilePickerAsync(new FilePickerOpenOptions
        {
            Title = "Add screenshots",
            AllowMultiple = true,
            FileTypeFilter = [new FilePickerFileType("Images") { Patterns = ["*.png", "*.jpg", "*.jpeg"] }],
        });
        foreach (var file in files)
        {
            await using var stream = await file.OpenReadAsync();
            using var memory = new MemoryStream();
            await stream.CopyToAsync(memory);
            if (!vm.AddAttachment(file.Name, memory.ToArray()))
                vm.Status = $"A screenshot could not be added (up to {ChatViewModel.MaxAttachments}, 5 MB each).";
        }
    }

    private void RemoveAttachment_Click(object? sender, Avalonia.Interactivity.RoutedEventArgs e)
    {
        if (sender is Control { DataContext: Attachment item } && DataContext is ChatViewModel vm) vm.Attachments.Remove(item);
    }

    public ChatView()
    {
        InitializeComponent();
        // tunnelling, so that the box has not pasted the text yet when a picture is on the clipboard
        InputBox.AddHandler(KeyDownEvent, InputBox_KeyDown, Avalonia.Interactivity.RoutingStrategies.Tunnel);
        SizeChanged += (_, e) => Arrange(e.NewSize.Width);
        // keep the newest message in view, also while an answer streams in
        DataContextChanged += (_, _) =>
        {
            if (DataContext is ChatViewModel vm)
                vm.ScrollRequested += () => Dispatcher.UIThread.Post(() => Scroller.ScrollToEnd(), DispatcherPriority.Background);
        };
    }
}