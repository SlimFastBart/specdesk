using System;
using System.Collections.Generic;
using System.Collections.ObjectModel;
using System.IO;
using System.Threading;
using System.Linq;
using System.Net.Http;
using System.Threading.Tasks;
using Avalonia.Threading;
using CommunityToolkit.Mvvm.ComponentModel;
using CommunityToolkit.Mvvm.Input;
using SpecdeskDesk.Models;
using SpecdeskDesk.Services;

namespace SpecdeskDesk.ViewModels;

// One changed file in the Changes list; the box says whether it goes into the next commit.
public sealed partial class GitFileItem : ObservableObject
{
    public GitFileItem(GitFileDto file, bool isChecked)
    {
        Path = file.Path;
        Status = file.Status;
        _isChecked = isChecked;
    }

    public string Path { get; }
    public string Status { get; }
    [ObservableProperty] private bool _isChecked;
    // Discard asks twice: the first click arms the button, the second throws the changes away
    [ObservableProperty][NotifyPropertyChangedFor(nameof(DiscardLabel))] private bool _isConfirmingDiscard;
    public string DiscardLabel => IsConfirmingDiscard ? "Sure?" : "Discard";

    public string Name => System.IO.Path.GetFileName(Path);
    public string Folder => System.IO.Path.GetDirectoryName(Path)?.Replace('\\', '/') ?? "";
    // one letter like GitHub Desktop: modified, added, deleted, renamed, untracked, conflict
    public string Badge => Status switch
    {
        "modified" => "M", "added" => "A", "deleted" => "D", "renamed" => "R", "untracked" => "U", _ => "!",
    };
}

// One line of a diff, drawn green, red or grey.
public sealed record DiffLine(string Text, string Kind)
{
    public bool IsAdd => Kind == "add";
    public bool IsDel => Kind == "del";
    public bool IsHunk => Kind == "hunk";
    public bool IsMeta => Kind == "meta";
}

// One row of the side by side diff: the old line on the left, the new one on the right.
public sealed record SplitLine(string Left, string LeftKind, string Right, string RightKind)
{
    public bool LeftDel => LeftKind == "del";
    public bool RightAdd => RightKind == "add";
    public bool IsHunk => LeftKind == "hunk";
    public bool LeftEmpty => LeftKind == "empty";
    public bool RightEmpty => RightKind == "empty";
}

public sealed record CommitItem(string Sha, string Subject, string Author, string When, string? Task = null)
{
    // the queue task an agent commit belongs to, shown after the author
    public string TaskLabel => Task is null ? "" : $"  ·  task {Task}";
}

// The Git tab: the branch of the project, what changed, a commit form and the latest commits.
// It never forces a push and never resets; undo is a revert.
public partial class GitViewModel : ViewModelBase
{
    private readonly SpecdeskClient _client;
    private readonly DispatcherTimer _timer = new() { Interval = TimeSpan.FromSeconds(30) };
    private readonly Dictionary<string, bool> _checked = [];
    private string _signature = "";
    private bool _updating;
    private int _busy;

    public ObservableCollection<string> Branches { get; } = [];
    public ObservableCollection<GitFileItem> Files { get; } = [];
    public ObservableCollection<DiffLine> Diff { get; } = [];
    public ObservableCollection<CommitItem> Commits { get; } = [];
    public ObservableCollection<SplitLine> SplitRows { get; } = [];
    // History: the files of the picked commit and the one whose diff is shown
    public ObservableCollection<GitFileItem> CommitFiles { get; } = [];
    [ObservableProperty] private CommitItem? _selectedCommit;
    [ObservableProperty] private GitFileItem? _selectedCommitFile;

    [ObservableProperty] private string _branch = "";
    [ObservableProperty] private string? _selectedBranch;
    [ObservableProperty] private string _sync = "";
    [ObservableProperty] private string _message = "";
    [ObservableProperty] private bool _isOnline = true;
    [ObservableProperty] private bool _isBusy;

    // New branch: a small inline form instead of a dialog
    [ObservableProperty] private bool _isCreatingBranch;
    [ObservableProperty] private string _newBranchName = "";

    // Merge: pick a branch, see what would come in, then merge it into the current branch
    public ObservableCollection<string> MergeSources { get; } = [];
    [ObservableProperty] private bool _isMerging;
    [ObservableProperty][NotifyCanExecuteChangedFor(nameof(MergeCommand))] private string? _mergeSource;
    [ObservableProperty] private string _mergeSummary = "";
    [ObservableProperty][NotifyCanExecuteChangedFor(nameof(MergeCommand))] private bool _canMerge;

    // Changes or History
    [ObservableProperty][NotifyPropertyChangedFor(nameof(ShowChanges))] private bool _showHistory;
    public bool ShowChanges => !ShowHistory;

    [ObservableProperty] private GitFileItem? _selectedFile;
    [ObservableProperty] private string _diffTitle = "";

    // Diff view: unified, side by side, or the whole file
    [ObservableProperty][NotifyPropertyChangedFor(nameof(IsUnified), nameof(IsSplit), nameof(IsWholeFile), nameof(ShowLines))] private string _diffMode = "unified";
    public bool IsUnified => DiffMode == "unified";
    public bool IsSplit => DiffMode == "split";
    public bool IsWholeFile => DiffMode == "file";
    public bool ShowLines => !IsSplit;

    // History search: plain words, author:name, file:path; and a filter for the agent's commits
    [ObservableProperty] private string _historyFilter = "";
    [ObservableProperty] private bool _agentOnly;
    private CancellationTokenSource? _searchDelay;

    // Stash
    [ObservableProperty][NotifyPropertyChangedFor(nameof(HasStash), nameof(PopLabel))] private int _stashCount;
    public bool HasStash => StashCount > 0;
    public string PopLabel => $"Pop stash ({StashCount})";
    public bool HasChanges => Files.Count > 0;

    // the project folder is watched, so the tab refreshes when git state changes instead of waiting for the timer
    private FileSystemWatcher? _watcher;
    private string? _watched;
    private CancellationTokenSource? _watchDelay;

    [ObservableProperty][NotifyCanExecuteChangedFor(nameof(CommitCommand))] private string _summary = "";
    [ObservableProperty] private string _description = "";

    public bool IsTaskBranch => Branch.StartsWith("task/", StringComparison.Ordinal);
    public string CountText => Files.Count == 1 ? "1 changed file" : $"{Files.Count} changed files";
    public string CommitLabel => $"Commit to {Branch}";
    public bool HasNoChanges => Files.Count == 0;
    // the hint in the diff pane shows while there is no diff
    public bool HasDiff => Diff.Count > 0 || SplitRows.Count > 0;
    public bool CanPull => Sync != "" && !IsBusy;

    // the box in the list header: all files, none, or (null) some
    public bool? AllChecked
    {
        get => Files.Count == 0 ? false : Files.All(f => f.IsChecked) ? true : Files.Any(f => f.IsChecked) ? null : false;
        set
        {
            foreach (var file in Files) file.IsChecked = value == true;
            OnPropertyChanged();
            CommitCommand.NotifyCanExecuteChanged();
        }
    }

    public GitViewModel(SpecdeskClient client)
    {
        _client = client;
        Diff.CollectionChanged += (_, _) => OnPropertyChanged(nameof(HasDiff));
        SplitRows.CollectionChanged += (_, _) => OnPropertyChanged(nameof(HasDiff));
        _timer.Tick += async (_, _) => { if (!IsBusy) await RefreshAsync(); };
        _timer.Start();
        _ = RefreshAsync();
    }

    private bool CanCommit() => !IsBusy && Summary.Trim().Length > 0 && Files.Any(f => f.IsChecked);

    partial void OnIsBusyChanged(bool value)
    {
        CommitCommand.NotifyCanExecuteChanged();
        OnPropertyChanged(nameof(CanPull));
    }

    partial void OnBranchChanged(string value)
    {
        OnPropertyChanged(nameof(IsTaskBranch));
        OnPropertyChanged(nameof(CommitLabel));
    }

    partial void OnSyncChanged(string value) => OnPropertyChanged(nameof(CanPull));

    // picking another branch in the list switches to it
    partial void OnSelectedBranchChanged(string? value)
    {
        if (_updating || value is null || value == Branch) return;
        _ = RunAsync(async () =>
        {
            await _client.GitCheckoutAsync(value);
            Message = $"Switched to {value}.";
        });
    }

    partial void OnSelectedFileChanged(GitFileItem? value) => _ = LoadDiffAsync(value, null);

    partial void OnSelectedCommitChanged(CommitItem? value) => _ = LoadCommitFilesAsync(value);

    partial void OnSelectedCommitFileChanged(GitFileItem? value) => _ = LoadDiffAsync(value, SelectedCommit?.Sha);

    // the diff pane follows the tab: the working changes, or the picked commit
    partial void OnShowHistoryChanged(bool value) =>
        _ = value ? LoadDiffAsync(SelectedCommitFile, SelectedCommit?.Sha) : LoadDiffAsync(SelectedFile, null);

    private async Task LoadCommitFilesAsync(CommitItem? commit)
    {
        CommitFiles.Clear();
        SelectedCommitFile = null;
        if (commit is null) return;
        try
        {
            var files = await _client.GetGitCommitFilesAsync(commit.Sha);
            if (SelectedCommit != commit) return;
            foreach (var dto in files) CommitFiles.Add(new GitFileItem(dto, false));
            SelectedCommitFile = CommitFiles.FirstOrDefault();
        }
        catch (HttpRequestException e) { Message = e.Message; }
    }

    // one place for the busy flag and the error message of every action
    private async Task RunAsync(Func<Task> action)
    {
        _busy++;
        IsBusy = true;
        try
        {
            await action();
            _signature = "";
        }
        catch (HttpRequestException e) { Message = e.Message; }
        finally
        {
            if (--_busy == 0) IsBusy = false;
        }
        await RefreshAsync();
    }

    public async Task RefreshAsync()
    {
        try
        {
            var state = await _client.GetGitAsync();
            IsOnline = true;
            var signature = string.Join('|', state.Branch, state.Upstream, state.Ahead, state.Behind,
                string.Join(',', state.Branches), string.Join(',', state.Files.Select(f => $"{f.Path}:{f.Status}")));
            if (signature != _signature)
            {
                _signature = signature;
                Apply(state);
            }
            if (ShowHistory) await LoadCommitsAsync();
        }
        catch (HttpRequestException e)
        {
            IsOnline = false;
            Message = e.Message;
        }
        catch (TaskCanceledException) { IsOnline = false; }
    }

    private void Apply(GitStateDto state)
    {
        foreach (var file in Files) _checked[file.Path] = file.IsChecked;
        _updating = true;
        Branch = state.Branch;
        Branches.Clear();
        foreach (var name in state.Branches) Branches.Add(name);
        SelectedBranch = state.Branch;
        _updating = false;
        MergeSources.Clear();
        foreach (var name in state.Branches.Where(b => b != state.Branch)) MergeSources.Add(name);

        var previous = SelectedFile?.Path;
        foreach (var file in Files) file.PropertyChanged -= OnFileChanged;
        Files.Clear();
        foreach (var dto in state.Files)
        {
            // a file seen before keeps its box, a new one starts ticked
            var item = new GitFileItem(dto, _checked.GetValueOrDefault(dto.Path, true));
            item.PropertyChanged += OnFileChanged;
            Files.Add(item);
        }
        SelectedFile = Files.FirstOrDefault(f => f.Path == previous) ?? Files.FirstOrDefault();

        StashCount = state.Stashes;
        OnPropertyChanged(nameof(HasChanges));
        Watch(state.Root);
        Sync = state.Upstream is null ? "not published"
            : state.Ahead == 0 && state.Behind == 0 ? "up to date"
            : $"{state.Ahead} to push, {state.Behind} to pull";
        OnPropertyChanged(nameof(CountText));
        OnPropertyChanged(nameof(HasNoChanges));
        OnPropertyChanged(nameof(AllChecked));
        CommitCommand.NotifyCanExecuteChanged();
    }

    // refresh shortly after anything changes in the project folder (git state or files)
    private void Watch(string? root)
    {
        if (root is null || root == _watched || !Directory.Exists(root)) return;
        _watcher?.Dispose();
        _watched = root;
        _watcher = new FileSystemWatcher(root) { IncludeSubdirectories = true, EnableRaisingEvents = true,
            NotifyFilter = NotifyFilters.FileName | NotifyFilters.LastWrite | NotifyFilters.DirectoryName };
        FileSystemEventHandler changed = (_, e) => OnDiskChanged(e.FullPath);
        _watcher.Changed += changed;
        _watcher.Created += changed;
        _watcher.Deleted += changed;
        _watcher.Renamed += (_, e) => OnDiskChanged(e.FullPath);
    }

    private static readonly string[] Noise = ["node_modules", "\\bin\\", "\\obj\\", ".venv", "__pycache__", "\\.git\\objects", "\\.git\\logs", ".lock"];

    private void OnDiskChanged(string path)
    {
        if (Noise.Any(n => path.Contains(n, StringComparison.OrdinalIgnoreCase))) return;
        _watchDelay?.Cancel();
        var delay = _watchDelay = new CancellationTokenSource();
        _ = Task.Delay(500, delay.Token).ContinueWith(t =>
        {
            if (!t.IsCanceled) Dispatcher.UIThread.Post(async () => { if (!IsBusy) await RefreshAsync(); });
        }, TaskScheduler.Default);
    }

    private void OnFileChanged(object? sender, System.ComponentModel.PropertyChangedEventArgs e)
    {
        if (e.PropertyName != nameof(GitFileItem.IsChecked)) return;
        OnPropertyChanged(nameof(AllChecked));
        CommitCommand.NotifyCanExecuteChanged();
    }

    private async Task LoadDiffAsync(GitFileItem? file, string? sha)
    {
        Diff.Clear();
        SplitRows.Clear();
        DiffTitle = file?.Path ?? "";
        if (file is null) return;
        try
        {
            var text = IsWholeFile ? await _client.GetGitFileAsync(file.Path, sha) : await _client.GetGitDiffAsync(file.Path, sha);
            if ((sha is null ? SelectedFile : SelectedCommitFile) != file) return; // another file was picked meanwhile
            if (IsSplit) BuildSplit(text);
            else foreach (var line in text.Split('\n'))
            {
                if (IsWholeFile) { Diff.Add(new DiffLine(line.TrimEnd('\r'), "")); continue; }
                var kind = line.StartsWith("@@", StringComparison.Ordinal) ? "hunk"
                    : line.StartsWith("+++", StringComparison.Ordinal) || line.StartsWith("---", StringComparison.Ordinal)
                      || line.StartsWith("diff ", StringComparison.Ordinal) || line.StartsWith("index ", StringComparison.Ordinal) ? "meta"
                    : line.StartsWith('+') ? "add"
                    : line.StartsWith('-') ? "del" : "";
                Diff.Add(new DiffLine(line.TrimEnd('\r'), kind));
            }
        }
        catch (HttpRequestException e) { Message = e.Message; }
    }

    // pair each run of removed lines with the run of added lines that follows it
    private void BuildSplit(string text)
    {
        var removed = new List<string>();
        var added = new List<string>();
        void Flush()
        {
            for (var i = 0; i < Math.Max(removed.Count, added.Count); i++)
                SplitRows.Add(new SplitLine(i < removed.Count ? removed[i] : "", i < removed.Count ? "del" : "empty",
                                            i < added.Count ? added[i] : "", i < added.Count ? "add" : "empty"));
            removed.Clear();
            added.Clear();
        }
        foreach (var raw in text.Split('\n'))
        {
            var line = raw.TrimEnd('\r');
            if (line.StartsWith("diff ", StringComparison.Ordinal) || line.StartsWith("index ", StringComparison.Ordinal)
                || line.StartsWith("+++", StringComparison.Ordinal) || line.StartsWith("---", StringComparison.Ordinal)
                || line.StartsWith("new file", StringComparison.Ordinal)) continue;
            if (line.StartsWith("@@", StringComparison.Ordinal)) { Flush(); SplitRows.Add(new SplitLine(line, "hunk", line, "hunk")); }
            else if (line.StartsWith('-')) removed.Add(line[1..]);
            else if (line.StartsWith('+')) added.Add(line[1..]);
            else { Flush(); var context = line.StartsWith(' ') ? line[1..] : line; SplitRows.Add(new SplitLine(context, "", context, "")); }
        }
        Flush();
    }

    partial void OnDiffModeChanged(string value) =>
        _ = ShowHistory ? LoadDiffAsync(SelectedCommitFile, SelectedCommit?.Sha) : LoadDiffAsync(SelectedFile, null);

    [RelayCommand] private void SetUnified() => DiffMode = "unified";
    [RelayCommand] private void SetSplit() => DiffMode = "split";
    [RelayCommand] private void SetWholeFile() => DiffMode = "file";

    private async Task LoadCommitsAsync()
    {
        var (query, author, file) = ParseFilter(HistoryFilter);
        var latest = await _client.GetGitLogAsync(query, author, file, AgentOnly);
        if (latest.Select(c => c.Sha).SequenceEqual(Commits.Select(c => c.Sha))) return;
        var picked = SelectedCommit?.Sha;
        Commits.Clear();
        foreach (var c in latest) Commits.Add(new CommitItem(c.Sha, c.Subject, c.Author, c.When, c.Task));
        SelectedCommit = Commits.FirstOrDefault(c => c.Sha == picked) ?? Commits.FirstOrDefault();
    }

    // "fix author:bart file:src/a.cs" -> text, author, file
    private static (string Query, string Author, string File) ParseFilter(string text)
    {
        string author = "", file = "";
        var words = new List<string>();
        foreach (var word in text.Split(' ', StringSplitOptions.RemoveEmptyEntries))
        {
            if (word.StartsWith("author:", StringComparison.OrdinalIgnoreCase)) author = word[7..];
            else if (word.StartsWith("file:", StringComparison.OrdinalIgnoreCase)) file = word[5..];
            else words.Add(word);
        }
        return (string.Join(' ', words), author, file);
    }

    partial void OnHistoryFilterChanged(string value) => _ = SearchSoonAsync();
    partial void OnAgentOnlyChanged(bool value) => _ = SearchSoonAsync();

    // wait a moment after the last key, then search
    private async Task SearchSoonAsync()
    {
        _searchDelay?.Cancel();
        var delay = _searchDelay = new CancellationTokenSource();
        try
        {
            await Task.Delay(300, delay.Token);
            if (ShowHistory) await LoadCommitsAsync();
        }
        catch (TaskCanceledException) { }
        catch (HttpRequestException e) { Message = e.Message; }
    }

    [RelayCommand]
    private async Task ShowChangesAsync()
    {
        ShowHistory = false;
        await Task.CompletedTask;
    }

    [RelayCommand]
    private async Task ShowHistoryTabAsync()
    {
        ShowHistory = true;
        try { await LoadCommitsAsync(); }
        catch (HttpRequestException e) { Message = e.Message; }
    }

    [RelayCommand]
    private Task RefreshNowAsync() => RunAsync(() => Task.CompletedTask);

    [RelayCommand(CanExecute = nameof(CanCommit))]
    private Task CommitAsync() => RunAsync(async () =>
    {
        var paths = Files.Where(f => f.IsChecked).Select(f => f.Path).ToList();
        await _client.GitCommitAsync(paths, Summary.Trim(), Description.Trim());
        Message = $"Committed {paths.Count} file(s) to {Branch}.";
        Summary = "";
        Description = "";
    });

    [RelayCommand]
    private Task PullAsync() => RunAsync(async () =>
    {
        await _client.GitPullAsync();
        Message = "Pulled.";
    });

    [RelayCommand]
    private Task PushAsync() => RunAsync(async () =>
    {
        await _client.GitPushAsync();
        Message = $"Pushed {Branch}.";
    });

    [RelayCommand]
    private Task StashAsync() => RunAsync(async () =>
    {
        await _client.GitStashAsync($"specdesk: {Branch}");
        Message = "Changes put aside. Pop the stash to bring them back.";
    });

    [RelayCommand]
    private Task PopStashAsync() => RunAsync(async () =>
    {
        await _client.GitStashPopAsync();
        Message = "Stash popped.";
    });

    [RelayCommand]
    private async Task DiscardAsync(GitFileItem file)
    {
        if (!file.IsConfirmingDiscard)
        {
            foreach (var other in Files) other.IsConfirmingDiscard = false;
            file.IsConfirmingDiscard = true;
            return;
        }
        await RunAsync(async () =>
        {
            await _client.GitDiscardAsync(file.Path);
            Message = $"Discarded the changes of {file.Name}.";
        });
    }

    [RelayCommand]
    private void BeginNewBranch()
    {
        NewBranchName = "";
        IsCreatingBranch = true;
    }

    [RelayCommand]
    private void CancelNewBranch() => IsCreatingBranch = false;

    [RelayCommand]
    private Task CreateBranchAsync()
    {
        var name = NewBranchName.Trim();
        if (name.Length == 0) return Task.CompletedTask;
        IsCreatingBranch = false;
        return RunAsync(async () =>
        {
            var created = await _client.GitNewBranchAsync(name);
            Message = $"Created and switched to {created}.";
        });
    }

    [RelayCommand]
    private void BeginMerge()
    {
        MergeSummary = "";
        CanMerge = false;
        IsMerging = true;
        // an agent branch is the usual thing to merge
        MergeSource = MergeSources.FirstOrDefault(b => b.StartsWith("task/", StringComparison.Ordinal)) ?? MergeSources.FirstOrDefault();
    }

    [RelayCommand]
    private void CancelMerge() => IsMerging = false;

    partial void OnMergeSourceChanged(string? value) => _ = LoadMergePreviewAsync(value);

    private async Task LoadMergePreviewAsync(string? branch)
    {
        CanMerge = false;
        if (branch is null) { MergeSummary = "No other branch to merge."; return; }
        try
        {
            var preview = await _client.GetGitMergePreviewAsync(branch);
            if (MergeSource != branch) return;
            var files = preview.Files.Count == 1 ? "1 file" : $"{preview.Files.Count} files";
            var conflicts = string.Join(", ", preview.Conflicts);
            var commits = preview.Commits.Count == 1 ? "1 commit" : $"{preview.Commits.Count} commits";
            MergeSummary = preview.Commits.Count == 0 ? $"{branch} has nothing new."
                : !preview.CanMerge ? $"Conflict in {conflicts}; merge blocked."
                : $"{commits}, {files} would come in.";
            CanMerge = preview.CanMerge && preview.Commits.Count > 0;
        }
        catch (HttpRequestException e) { MergeSummary = e.Message; }
    }

    private bool CanRunMerge() => CanMerge && MergeSource is not null && !IsBusy;

    [RelayCommand(CanExecute = nameof(CanRunMerge))]
    private Task MergeAsync()
    {
        var source = MergeSource!;
        IsMerging = false;
        return RunAsync(async () =>
        {
            await _client.GitMergeAsync(source);
            Message = $"Merged {source} into {Branch}.";
        });
    }

    [RelayCommand]
    private Task RevertAsync(CommitItem commit) => RunAsync(async () =>
    {
        await _client.GitRevertAsync(commit.Sha);
        Message = $"Reverted {commit.Sha}.";
        await LoadCommitsAsync();
    });
}