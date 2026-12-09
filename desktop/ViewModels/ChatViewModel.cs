using System;
using System.Collections.ObjectModel;
using System.Linq;
using System.Net.Http;
using System.Text.Json;
using System.Text.RegularExpressions;
using System.Threading.Tasks;
using CommunityToolkit.Mvvm.ComponentModel;
using CommunityToolkit.Mvvm.Input;
using SpecdeskDesk.Models;
using SpecdeskDesk.Services;

namespace SpecdeskDesk.ViewModels;

// The spec chat: many conversations, each turning a sentence into questions or a spec draft.
public partial class ChatViewModel : ViewModelBase
{
    private const string DraftReady = "Spec is ready. Open it with Show spec, then approve it or ask for changes.";

    private readonly SpecdeskClient _client;
    private int? _conversationId;
    private int _draftId;
    private string _raw = "";

    // raised with the task number after a draft was written into the queue
    public event Action<string>? SpecApproved;
    // raised when the newest message should come into view
    public event Action? ScrollRequested;

    public ObservableCollection<ChatMessage> Messages { get; } = [];

    // Screenshots pasted or picked for the next message; the server limits the count and the size.
    public const int MaxAttachments = 4;
    private const int MaxAttachmentBytes = 5 * 1024 * 1024;
    public ObservableCollection<Attachment> Attachments { get; } = [];
    public bool HasAttachments => Attachments.Count > 0;

    // Returns false when the picture is not an image, too large, or the message already has the maximum.
    public bool AddAttachment(string name, byte[] data)
    {
        if (Attachments.Count >= MaxAttachments || data.Length > MaxAttachmentBytes) return false;
        try
        {
            using var stream = new System.IO.MemoryStream(data);
            Attachments.Add(new Attachment(name, data, new Avalonia.Media.Imaging.Bitmap(stream)));
            return true;
        }
        catch (Exception)
        {
            return false;
        }
    }
    public ObservableCollection<ChatItem> Pinned { get; } = [];
    public ObservableCollection<ChatItem> Others { get; } = [];
    private System.Collections.Generic.List<ChatItem> _items = [];
    private readonly System.Collections.Generic.HashSet<int> _pins = LoadPins();

    [ObservableProperty] private bool _hasPinned;

    [ObservableProperty]
    [NotifyCanExecuteChangedFor(nameof(SendCommand))]
    private string _input = "";

    [ObservableProperty]
    [NotifyCanExecuteChangedFor(nameof(SendCommand))]
    private bool _isBusy;

    [ObservableProperty] private string _status = "Type one sentence about what you want built.";
    [ObservableProperty] private string _draftMarkdown = "";
    [ObservableProperty] private string _draftProblems = "";

    // The spec panel: a pending draft (with Approve and Reject) or an approved spec (read only).
    // It can be closed and opened again with Show spec.
    [ObservableProperty]
    [NotifyPropertyChangedFor(nameof(CanShowSpec))]
    private bool _hasSpec;

    [ObservableProperty]
    [NotifyPropertyChangedFor(nameof(CanShowSpec))]
    private bool _specOpen;

    [ObservableProperty] private string _specTitle = "SPEC DRAFT";
    public bool CanShowSpec => HasSpec && !SpecOpen;

    [RelayCommand] private void ShowSpec() => SpecOpen = true;
    [RelayCommand] private void CloseSpec() => SpecOpen = false;

    // An approved spec stays readable, without the approve and reject buttons.
    private void ShowSaved(string markdown)
    {
        DraftMarkdown = markdown;
        SpecTitle = "APPROVED SPEC";
        HasSpec = true;
        SpecOpen = false;
    }

    [ObservableProperty]
    [NotifyCanExecuteChangedFor(nameof(ApproveCommand))]
    [NotifyCanExecuteChangedFor(nameof(RejectCommand))]
    private bool _hasDraft;

    [ObservableProperty]
    [NotifyCanExecuteChangedFor(nameof(ApproveCommand))]
    private bool _draftIsClean;

    public ChatViewModel(SpecdeskClient client)
    {
        _client = client;
        Attachments.CollectionChanged += (_, _) =>
        {
            OnPropertyChanged(nameof(HasAttachments));
            SendCommand.NotifyCanExecuteChanged();
        };
        _ = RefreshConversationsAsync();
    }

    // The model answers in <questions> or <spec> tags; show them as readable text.
    internal static string Clean(string raw)
    {
        var t = raw.Trim();
        if (t.StartsWith("<spec>")) return DraftReady;
        var m = Regex.Match(t, @"<questions>(.*?)</questions>", RegexOptions.Singleline);
        return m.Success ? "A few questions first:\n\n" + m.Groups[1].Value.Trim() : t;
    }

    // ---- chat list: pinned chats on top, the rest below ----

    private async Task RefreshConversationsAsync()
    {
        try
        {
            var list = await _client.ListConversationsAsync();
            _items = list.Select(c => new ChatItem(c, this) { IsPinned = _pins.Contains(c.Id), IsSelected = c.Id == _conversationId }).ToList();
            RebuildLists();
        }
        catch (Exception e) when (e is HttpRequestException or TaskCanceledException) { }
    }

    private void RebuildLists()
    {
        Pinned.Clear();
        Others.Clear();
        foreach (var item in _items) (item.IsPinned ? Pinned : Others).Add(item);
        HasPinned = Pinned.Count > 0;
    }

    public void Open(ChatItem item) => _ = OpenAsync(item.Id);

    private async Task OpenAsync(int id)
    {
        try
        {
            var detail = await _client.GetConversationAsync(id);
            var draft = await _client.GetDraftAsync(id);
            _conversationId = id;
            foreach (var i in _items) i.IsSelected = i.Id == id;
            Messages.Clear();
            foreach (var m in detail?.Messages ?? [])
                Messages.Add(new ChatMessage(m.Role == "user", Clean(m.Text)));
            ClearDraft();
            if (draft is { Status: "draft" }) ShowDraft(draft.Id, draft.Markdown, draft.Problems);
            else if (draft is { Status: "approved" }) ShowSaved(draft.Markdown);
            Status = HasDraft ? "A spec draft is waiting for your decision." : "Continue the conversation.";
            ScrollRequested?.Invoke();
        }
        catch (Exception e) when (e is HttpRequestException or TaskCanceledException)
        {
            Status = "could not open the conversation";
        }
    }

    public void TogglePin(ChatItem item)
    {
        item.IsPinned = !item.IsPinned;
        if (item.IsPinned) _pins.Add(item.Id); else _pins.Remove(item.Id);
        SavePins();
        RebuildLists();
    }

    public async void Rename(ChatItem item)
    {
        var title = item.EditText.Trim();
        item.IsEditing = false;
        if (title.Length == 0 || title == item.Title) return;
        try
        {
            await _client.RenameConversationAsync(item.Id, title);
            item.Title = title;
        }
        catch (Exception e) when (e is HttpRequestException or TaskCanceledException)
        {
            Status = "could not rename the chat";
        }
    }

    // Removes a conversation with its messages and draft; if it was the open one the chat starts over.
    public async void Delete(ChatItem item)
    {
        try
        {
            await _client.DeleteConversationAsync(item.Id);
            _pins.Remove(item.Id);
            SavePins();
            if (item.Id == _conversationId) NewChat();
            await RefreshConversationsAsync();
        }
        catch (Exception e) when (e is HttpRequestException or TaskCanceledException)
        {
            Status = "could not delete the chat";
        }
    }

    // Pins are only a view setting, so they live in a small file next to the app, not on the server.
    private static string PinsFile => System.IO.Path.Combine(
        Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), "specdesk-desk", "pins.json");

    private static System.Collections.Generic.HashSet<int> LoadPins()
    {
        try { return JsonSerializer.Deserialize<System.Collections.Generic.HashSet<int>>(System.IO.File.ReadAllText(PinsFile)) ?? []; }
        catch (Exception) { return []; }
    }

    private void SavePins()
    {
        try
        {
            System.IO.Directory.CreateDirectory(System.IO.Path.GetDirectoryName(PinsFile)!);
            System.IO.File.WriteAllText(PinsFile, JsonSerializer.Serialize(_pins));
        }
        catch (Exception) { }
    }

    [RelayCommand]
    private void NewChat()
    {
        _conversationId = null;
        Messages.Clear();
        ClearDraft();
        foreach (var i in _items) i.IsSelected = false;
        Status = "Type one sentence about what you want built.";
    }
    private bool CanSend() => !IsBusy && (!string.IsNullOrWhiteSpace(Input) || Attachments.Count > 0);

    [RelayCommand(CanExecute = nameof(CanSend))]
    private async Task SendAsync()
    {
        var text = Input.Trim();
        var pictures = Attachments.ToList();
        Input = "";
        Attachments.Clear();
        IsBusy = true;
        var shown = pictures.Count == 0 ? text : $"{text}\n[{pictures.Count} screenshot(s) attached]".Trim();
        Messages.Add(new ChatMessage(true, shown));
        var answer = new ChatMessage(false, "Thinking...");
        Messages.Add(answer);
        _raw = "";
        Status = "the model is working...";
        ScrollRequested?.Invoke();
        try
        {
            var title = text.Length == 0 ? "Screenshot" : text.Length > 40 ? text[..40] + "..." : text;
            _conversationId ??= await _client.CreateConversationAsync(title);
            await foreach (var e in _client.SendMessageAsync(_conversationId.Value, text, pictures.Select(p => (p.Name, p.Data)).ToList()))
                Handle(e, answer);
            answer.Text = Clean(_raw);
            Status = HasDraft ? "Spec is ready: review it and approve." : "Answer the questions or add details.";
        }
        catch (HttpRequestException ex)
        {
            Status = "server error: " + ex.Message;
        }
        finally
        {
            if (string.IsNullOrWhiteSpace(answer.Text) || answer.Text == "Thinking...") Messages.Remove(answer);
            IsBusy = false;
            await RefreshConversationsAsync();
            ScrollRequested?.Invoke();
        }
    }

    // One server event: streamed text, a spec draft or an error.
    private void Handle(ServerEvent e, ChatMessage answer)
    {
        switch (e.Name)
        {
            case "text":
                _raw += e.Data.GetProperty("text").GetString();
                // tagged replies are shown cleaned at the end; while they stream, say so
                answer.Text = _raw.TrimStart().StartsWith('<') ? "Thinking..." : _raw;
                ScrollRequested?.Invoke();
                break;
            case "spec":
                var problems = e.Data.GetProperty("problems").EnumerateArray().Select(p => p.GetString() ?? "").ToList();
                ShowDraft(e.Data.GetProperty("draft_id").GetInt32(),
                          e.Data.GetProperty("markdown").GetString() ?? "", problems);
                break;
            case "error":
                Messages.Add(new ChatMessage(false, "Error: " + e.Data.GetProperty("message").GetString()));
                break;
        }
    }

    private void ShowDraft(int id, string markdown, System.Collections.Generic.IReadOnlyList<string> problems)
    {
        _draftId = id;
        DraftMarkdown = markdown;
        DraftProblems = problems.Count == 0 ? "No problems found." : string.Join("\n", problems);
        DraftIsClean = problems.Count == 0;
        HasDraft = true;
        SpecTitle = "SPEC DRAFT";
        HasSpec = true;
        SpecOpen = true;
    }

    private bool CanApprove() => HasDraft && DraftIsClean;

    [RelayCommand(CanExecute = nameof(CanApprove))]
    private async Task ApproveAsync()
    {
        try
        {
            var markdown = DraftMarkdown;
            var number = await _client.ApproveDraftAsync(_conversationId!.Value, _draftId);
            Messages.Add(new ChatMessage(false, $"Spec saved as task {number}. It is now in the queue."));
            Status = $"Task {number} written to the project.";
            ClearDraft();
            ShowSaved(markdown);
            SpecApproved?.Invoke(number);
        }
        catch (HttpRequestException ex)
        {
            Status = ex.Message;
        }
    }

    [RelayCommand(CanExecute = nameof(HasDraft))]
    private async Task RejectAsync()
    {
        try
        {
            await _client.RejectDraftAsync(_conversationId!.Value);
            Status = "Draft rejected. Tell me what to change.";
            ClearDraft();
        }
        catch (HttpRequestException ex)
        {
            Status = ex.Message;
        }
    }

    private void ClearDraft()
    {
        HasDraft = false;
        HasSpec = false;
        SpecOpen = false;
        DraftMarkdown = "";
        DraftProblems = "";
    }
}