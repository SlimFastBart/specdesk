using System;
using Avalonia;
using Avalonia.Controls;
using Avalonia.Input;
using SpecdeskDesk.Models;
using SpecdeskDesk.ViewModels;

namespace SpecdeskDesk.Views;

// Drag and drop for the board: a card moves between Backlog and Up next, and is reordered in Up next.
public partial class QueueView : UserControl
{
    private Point _pressedAt;
    private PointerPressedEventArgs? _pressedArgs;
    private bool _pressed;
    private bool _dragging;

    public QueueView()
    {
        InitializeComponent();
        foreach (var zone in new[] { BacklogZone, StagedZone })
        {
            zone.AddHandler(DragDrop.DragOverEvent, OnDragOver);
            zone.AddHandler(DragDrop.DragLeaveEvent, (s, _) => ((StyledElement)s!).Classes.Set("over", false));
        }
        SizeChanged += (_, e) => Arrange(e.NewSize.Width);
        BacklogZone.AddHandler(DragDrop.DropEvent, OnDropBacklog);
        StagedZone.AddHandler(DragDrop.DropEvent, OnDropStaged);
    }

    // A narrow window puts the task details under the board instead of beside it.
    private void Arrange(double width)
    {
        var narrow = width < 1000;
        Grid.SetColumn(Detail, narrow ? 0 : 3);
        Grid.SetColumnSpan(Detail, narrow ? 4 : 1);
        Grid.SetRow(Detail, narrow ? 1 : 0);
        Grid.SetRowSpan(Detail, narrow ? 1 : 2);
        Detail.Width = narrow ? double.NaN : 320;
        Detail.Height = narrow ? 280 : double.NaN;
        Detail.Margin = narrow ? new Thickness(0, 12, 0, 0) : new Thickness(12, 0, 0, 0);
    }

    private QueueViewModel? Vm => DataContext as QueueViewModel;

    // A click selects the card; moving the pointer far enough with the button down starts a drag.
    private void Card_Pressed(object? sender, PointerPressedEventArgs e)
    {
        _pressedAt = e.GetPosition(this);
        _pressedArgs = e;
        _pressed = true;
        _dragging = false;
    }

    private async void Card_Moved(object? sender, PointerEventArgs e)
    {
        if (!_pressed || _dragging || sender is not Border { DataContext: TaskDto task }) return;
        var moved = e.GetPosition(this) - _pressedAt;
        if (Math.Abs(moved.X) + Math.Abs(moved.Y) < 8) return;
        _dragging = true;
        var data = new DataTransfer();
        data.Add(DataTransferItem.CreateText(task.Number));
        if (_pressedArgs is not null) await DragDrop.DoDragDropAsync(_pressedArgs, data, DragDropEffects.Move);
        _pressed = false;
    }

    private void Card_Released(object? sender, PointerReleasedEventArgs e)
    {
        if (_pressed && !_dragging && sender is Border { DataContext: TaskDto task })
            Vm?.SelectCommand.Execute(task);
        _pressed = false;
        _dragging = false;
    }

    private void OnDragOver(object? sender, DragEventArgs e)
    {
        e.DragEffects = DragDropEffects.Move;
        ((StyledElement)sender!).Classes.Set("over", true);
    }

    private void OnDropBacklog(object? sender, DragEventArgs e)
    {
        BacklogZone.Classes.Set("over", false);
        if (e.DataTransfer.TryGetText() is { } number) Vm?.MoveToBacklog(number);
    }

    // The drop position decides where in Up next the card lands: after every card whose middle is above it.
    private void OnDropStaged(object? sender, DragEventArgs e)
    {
        StagedZone.Classes.Set("over", false);
        if (e.DataTransfer.TryGetText() is not { } number || StagedItems.ItemsPanelRoot is not { } panel) return;
        var y = e.GetPosition(panel).Y;
        var index = 0;
        foreach (var child in panel.Children)
            if (child.Bounds.Center.Y < y) index++;
        Vm?.MoveToStaged(number, index);
    }
}