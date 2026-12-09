using CommunityToolkit.Mvvm.ComponentModel;

namespace SpecdeskDesk.ViewModels;

// One bubble of the chat. The text grows while an answer streams in.
public partial class ChatMessage : ObservableObject
{
    public ChatMessage(bool isUser, string text)
    {
        IsUser = isUser;
        _text = text;
    }

    public bool IsUser { get; }

    [ObservableProperty] private string _text;
}