using System;
using System.Collections.Generic;
using System.Collections.ObjectModel;
using System.Globalization;
using System.Linq;
using System.Net.Http;
using System.Threading.Tasks;
using Avalonia.Threading;
using CommunityToolkit.Mvvm.ComponentModel;
using CommunityToolkit.Mvvm.Input;
using SpecdeskDesk.Models;
using SpecdeskDesk.Services;

namespace SpecdeskDesk.ViewModels;

// One finished job in the history strip.
public sealed record HistoryItem(string Job, string Outcome, string Duration);

// The board: Backlog, Up next (an ordered queue you can rearrange) and Finished.
// "Start queue" feeds the Up next tasks to the agent one at a time.
public partial class QueueViewModel : ViewModelBase
{
    private readonly SpecdeskClient _client;
    private readonly DispatcherTimer _timer = new() { Interval = TimeSpan.FromSeconds(3) };
    private List<TaskDto> _all = [];
    private readonly List<string> _stagedNumbers = [];
    private DateTime? _since;
    private string? _wantedNumber;
    private string _signature = "";

    // the queue runner: the task handed to the agent and whether the agent was seen working on it
    private string? _inflight;
    private bool _seenRunning;
    private DateTime _triggeredAt;

    public ObservableCollection<TaskDto> Backlog { get; } = [];
    public ObservableCollection<TaskDto> Running { get; } = [];
    public ObservableCollection<TaskDto> Staged { get; } = [];
    public bool ShowHint => Staged.Count == 0 && Running.Count == 0;
    private string? _runningJob;
    public ObservableCollection<TaskDto> Finished { get; } = [];
    public ObservableCollection<HistoryItem> History { get; } = [];

    [ObservableProperty] private bool _isOnline;
    [ObservableProperty] private string _connection = "connecting...";
    [ObservableProperty] private string _message = "";

    // what the agent is doing right now
    [ObservableProperty] private bool _isRunning;
    [ObservableProperty] private string _nowTitle = "Agent is idle";
    [ObservableProperty] private string _nowDetail = "Drag tasks to Up next and press Start queue.";
    [ObservableProperty] private string _elapsed = "";

    [ObservableProperty]
    [NotifyCanExecuteChangedFor(nameof(ToggleQueueCommand))]
    [NotifyPropertyChangedFor(nameof(QueueButton))]
    private bool _isQueueActive;

    public string QueueButton => IsQueueActive ? "Stop queue" : "Start queue";

    // the selected task with its spec and report
    [ObservableProperty]
    [NotifyPropertyChangedFor(nameof(HasSelection))]
    [NotifyCanExecuteChangedFor(nameof(RunSelectedCommand))]
    private TaskDto? _selected;
    [ObservableProperty] private string _detailText = "";
    public bool HasSelection => Selected is not null;

    // finished tasks: accept the result by hand, or run again with feedback
    public bool IsFinishedSelected => Selected is { Verdict: not null };
    public bool CanAccept => Selected is { Verdict: not null } t && t.Verdict is not ("GREEN" or "ACCEPTED") && t.Number != _runningJob;
    public bool CanRerun => IsFinishedSelected && Selected!.Verdict != "ACCEPTED" && Selected!.Number != _runningJob && !IsRunning;
    [ObservableProperty] private bool _isCommenting;
    [ObservableProperty] private string _commentText = "";

    public QueueViewModel(SpecdeskClient client)
    {
        _client = client;
        _timer.Tick += async (_, _) =>
        {
            UpdateElapsed();
            await RefreshAsync();
        };
        _timer.Start();
        _ = RefreshAsync();
    }

    // A task that waits to be run: its spec says todo and no run gave a verdict yet.
    private bool IsWaiting(TaskDto t) => t.Status == "todo" && t.Verdict is null && t.Number != _runningJob;

    // Called after a spec was approved: select the new task as soon as it shows up.
    public void Focus(string number)
    {
        _wantedNumber = number;
        _ = RefreshAsync();
    }

    [RelayCommand]
    private void Select(TaskDto task) => Selected = task;

    partial void OnSelectedChanged(TaskDto? value)
    {
        IsCommenting = false;
        OnPropertyChanged(nameof(IsFinishedSelected));
        OnPropertyChanged(nameof(CanAccept));
        OnPropertyChanged(nameof(CanRerun));
        _ = LoadDetailAsync(value);
    }

    [RelayCommand]
    private async Task AcceptSelectedAsync()
    {
        if (Selected is not { } task) return;
        try
        {
            await _client.AcceptTaskAsync(task.Number);
            Message = $"Task {task.Number} marked as completed.";
            _signature = "";
            await RefreshAsync();
        }
        catch (HttpRequestException e) { Message = e.Message; }
    }

    [RelayCommand] private void StartComment() => IsCommenting = true;
    [RelayCommand] private void CancelComment() => IsCommenting = false;

    [RelayCommand]
    private async Task RerunWithCommentAsync()
    {
        if (Selected is not { } task) return;
        try
        {
            await _client.RunTaskAsync(task.Number, CommentText);
            Message = $"Task {task.Number} queued again with your comment.";
            CommentText = "";
            IsCommenting = false;
        }
        catch (HttpRequestException e) { Message = e.Message; }
    }

    private async Task LoadDetailAsync(TaskDto? task)
    {
        if (task is null) { DetailText = ""; return; }
        try
        {
            var d = await _client.GetTaskDetailAsync(task.Number);
            DetailText = string.IsNullOrWhiteSpace(d?.Report) ? d?.Spec ?? "" : $"{d!.Spec}\n\n--- REPORT ---\n{d.Report}";
            // the commits the agent made for this task, from git
            var commits = await _client.GetTaskCommitsAsync(task.Number);
            if (commits.Count > 0)
                DetailText += "\n\n--- COMMITS ---\n" + string.Join("\n", commits.Select(c => $"{c.Sha}  {c.Subject}  ({c.When})"));
        }
        catch (Exception e) when (e is HttpRequestException or TaskCanceledException)
        {
            DetailText = "";
        }
    }

    // Drag and drop: put a waiting task into Up next at an index (or reorder it there).
    public void MoveToStaged(string number, int index)
    {
        if (!_all.Any(t => t.Number == number && IsWaiting(t))) return;
        var from = _stagedNumbers.IndexOf(number);
        if (from >= 0 && from < index) index--;
        _stagedNumbers.Remove(number);
        _stagedNumbers.Insert(Math.Clamp(index, 0, _stagedNumbers.Count), number);
        RebuildColumns();
        ToggleQueueCommand.NotifyCanExecuteChanged();
    }

    public void MoveToBacklog(string number)
    {
        if (_stagedNumbers.Remove(number)) RebuildColumns();
        ToggleQueueCommand.NotifyCanExecuteChanged();
    }

    private void RebuildColumns()
    {
        var waiting = _all.Where(IsWaiting).ToList();
        Replace(Running, _all.Where(t => t.Number == _runningJob).Select(t => t with { Running = true }));
        OnPropertyChanged(nameof(ShowHint));
        _stagedNumbers.RemoveAll(n => waiting.All(t => t.Number != n));
        Replace(Staged, _stagedNumbers.Select(n => waiting.First(t => t.Number == n)));
        Replace(Backlog, waiting.Where(t => !_stagedNumbers.Contains(t.Number)));
        Replace(Finished, _all.Where(t => !IsWaiting(t) && t.Number != _runningJob).OrderByDescending(t => t.Number));
    }

    private static void Replace(ObservableCollection<TaskDto> target, IEnumerable<TaskDto> items)
    {
        target.Clear();
        foreach (var t in items) target.Add(t);
    }

    [RelayCommand]
    private async Task RefreshAsync()
    {
        try
        {
            var tasks = await _client.GetTasksAsync();
            var agent = await _client.GetAgentAsync();
            var history = await _client.GetHistoryAsync();

            _runningJob = agent.State == "running" ? agent.Job : null;
            var signature = _runningJob + "|" + string.Join("|", tasks.Select(t => t.Number + t.Badge));
            if (signature != _signature)
            {
                _signature = signature;
                _all = tasks.ToList();
                RebuildColumns();
                // the selected card was built from the old list: point it at the fresh data
                if (Selected is { } open && _all.FirstOrDefault(t => t.Number == open.Number) is { } fresh) Selected = fresh;
            }
            if (_wantedNumber is not null && _all.FirstOrDefault(t => t.Number == _wantedNumber) is { } wanted)
            {
                Selected = wanted;
                _wantedNumber = null;
            }

            History.Clear();
            foreach (var h in history.Take(5))
                History.Add(new HistoryItem(h.Job, h.Outcome ?? "-", h.Seconds is { } s ? $"{s:0}s" : ""));

            ShowAgent(agent);
            await DriveQueueAsync(agent);
            IsOnline = true;
            Connection = "connected";
        }
        catch (Exception e) when (e is HttpRequestException or TaskCanceledException)
        {
            IsOnline = false;
            IsRunning = false;
            Connection = "server not reachable";
            NowTitle = "Server not reachable";
            NowDetail = "Start it with: uv run python -m specdesk";
        }
    }

    private void ShowAgent(AgentDto agent)
    {
        IsRunning = agent.State == "running";
        if (IsRunning)
        {
            var title = _all.FirstOrDefault(t => t.Number == agent.Job)?.Title;
            NowTitle = $"Working on task {agent.Job}";
            NowDetail = title ?? "";
            _since = DateTime.TryParse(agent.Time, CultureInfo.InvariantCulture, DateTimeStyles.None, out var d) ? d : null;
            UpdateElapsed();
        }
        else
        {
            _since = null;
            Elapsed = "";
            NowTitle = IsQueueActive ? "Queue is running" : "Agent is idle";
            NowDetail = agent.Job is null ? "Drag tasks to Up next and press Start queue."
                                           : $"Last job {agent.Job}: {agent.Outcome ?? "-"}";
        }
    }

    private void UpdateElapsed()
    {
        if (_since is { } s && IsRunning)
        {
            var span = DateTime.Now - s;
            Elapsed = span.TotalSeconds < 0 ? "" : $"{(int)span.TotalMinutes}:{span.Seconds:00}";
        }
    }

    // Feeds the Up next tasks to the agent one by one: wait until it is idle, queue the first, wait until it ends.
    private async Task DriveQueueAsync(AgentDto agent)
    {
        if (!IsQueueActive) return;
        if (_inflight is not null)
        {
            if (agent.State == "running") _seenRunning = true;
            else if (_seenRunning) _inflight = null;
            else if ((DateTime.Now - _triggeredAt).TotalSeconds > 90)
            {
                Message = "The agent did not pick the task up. Is the spec-forge watcher running?";
                IsQueueActive = false;
                _inflight = null;
                return;
            }
            if (_inflight is not null) return;
        }
        if (agent.State == "running") return;
        if (_stagedNumbers.Count == 0)
        {
            IsQueueActive = false;
            Message = "Queue finished.";
            return;
        }
        var next = _stagedNumbers[0];
        try
        {
            await _client.RunTaskAsync(next);
            _stagedNumbers.RemoveAt(0);
            RebuildColumns();
            _inflight = next;
            _seenRunning = false;
            _triggeredAt = DateTime.Now;
            Message = $"Task {next} sent to the agent.";
        }
        catch (HttpRequestException e)
        {
            Message = e.Message;
            IsQueueActive = false;
        }
    }

    private bool CanToggle() => IsQueueActive || Staged.Count > 0;

    // One button: starts the queue, or stops it (the running task finishes first).
    [RelayCommand(CanExecute = nameof(CanToggle))]
    private void ToggleQueue()
    {
        if (IsQueueActive)
        {
            IsQueueActive = false;
            Message = "Queue stopped. The running task finishes first.";
            return;
        }
        IsQueueActive = true;
        Message = "Queue started.";
        _ = RefreshAsync();
    }

    private bool CanRun() => Selected is { } t && IsWaiting(t) && !IsRunning && t.Verdict is null;

    partial void OnIsRunningChanged(bool value)
    {
        RunSelectedCommand.NotifyCanExecuteChanged();
        OnPropertyChanged(nameof(CanRerun));
    }

    // Run the selected task right now, ahead of the queue.
    [RelayCommand(CanExecute = nameof(CanRun))]
    private async Task RunSelectedAsync()
    {
        if (Selected is not { } task) return;
        try
        {
            await _client.RunTaskAsync(task.Number);
            Message = $"Task {task.Number} queued. The agent picks it up in a moment.";
        }
        catch (HttpRequestException e)
        {
            Message = e.Message;
        }
    }
}

// Maps a task status text to one of the kinds the view colours.
public static class TaskStatus
{
    public static string Kind(string status) => status.ToLowerInvariant() switch
    {
        var s when s.Contains("todo") || s.Contains("queued") => "todo",
        var s when s.Contains("done") || s.Contains("green") || s.Contains("merged") || s.Contains("accepted") => "done",
        var s when s.Contains("red") || s.Contains("fail") => "bad",
        _ => "other",
    };
}