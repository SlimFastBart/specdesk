using CommunityToolkit.Mvvm.ComponentModel;
using CommunityToolkit.Mvvm.Input;
using SpecdeskDesk.Models;

namespace SpecdeskDesk.ViewModels;

// One row of the chat list: the conversation plus what the app adds (pinned, selected, being renamed).
public partial class ChatItem : ObservableObject
{
    private readonly ChatViewModel _owner;

    public ChatItem(ConversationDto dto, ChatViewModel owner)
    {
        _owner = owner;
        Id = dto.Id;
        _title = dto.Title;
        Messages = dto.Messages;
    }

    public int Id { get; }
    public int Messages { get; }

    [ObservableProperty] private string _title;
    [ObservableProperty] private bool _isSelected;
    [ObservableProperty] private bool _isEditing;
    [ObservableProperty] private string _editText = "";

    [ObservableProperty]
    [NotifyPropertyChangedFor(nameof(PinLabel))]
    private bool _isPinned;

    public string PinLabel => IsPinned ? "Unpin" : "Pin to top";

    [RelayCommand] private void Open() => _owner.Open(this);
    [RelayCommand] private void Pin() => _owner.TogglePin(this);
    [RelayCommand] private void BeginRename() { EditText = Title; IsEditing = true; }
    [RelayCommand] private void CancelRename() => IsEditing = false;
    [RelayCommand] private void CommitRename() => _owner.Rename(this);
    [RelayCommand] private void Delete() => _owner.Delete(this);
}