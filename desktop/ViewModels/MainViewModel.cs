using System;
using System.Collections.Generic;
using System.IO;
using Avalonia;
using Avalonia.Styling;
using CommunityToolkit.Mvvm.ComponentModel;
using CommunityToolkit.Mvvm.Input;
using SpecdeskDesk.Services;

namespace SpecdeskDesk.ViewModels;

// One entry of the sidebar and the page it opens.
public sealed record NavItem(string Title, string Hint, ViewModelBase Page);

// The window: a sidebar of pages, each with its own view model.
public partial class MainViewModel : ViewModelBase
{
    public QueueViewModel Queue { get; }
    public ChatViewModel Chat { get; }
    public GitViewModel Git { get; }
    public IReadOnlyList<NavItem> Pages { get; }

    [ObservableProperty] private NavItem _current;
    // "Rebuild and restart": only offered when this build sits inside its source folder.
    private static readonly string? SourceFolder = Restarter.FindProject(AppContext.BaseDirectory);
    public bool CanRestart => SourceFolder is not null;

    [RelayCommand]
    private void Restart()
    {
        if (SourceFolder is null) return;
        var dll = typeof(MainViewModel).Assembly.Location;
        if (Restarter.Start(SourceFolder, dll))
            (Application.Current?.ApplicationLifetime as Avalonia.Controls.ApplicationLifetimes.IClassicDesktopStyleApplicationLifetime)?.Shutdown();
    }
    [ObservableProperty] private bool _isLightTheme = LoadIsLightTheme();

    // A view setting like the pins, so it is saved next to them.
    private static string ThemeFile => Path.Combine(
        Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), "specdesk-desk", "theme.txt");

    // anything but a readable "Light" means Dark
    public static bool LoadIsLightTheme()
    {
        try { return File.ReadAllText(ThemeFile).Trim() == "Light"; }
        catch (Exception) { return false; }
    }

    public static void ApplyTheme(bool light)
    {
        if (Application.Current is { } app)
            app.RequestedThemeVariant = light ? ThemeVariant.Light : ThemeVariant.Dark;
    }

    partial void OnIsLightThemeChanged(bool value)
    {
        ApplyTheme(value);
        try
        {
            Directory.CreateDirectory(Path.GetDirectoryName(ThemeFile)!);
            File.WriteAllText(ThemeFile, value ? "Light" : "Dark");
        }
        catch (Exception) { }
    }

    public MainViewModel() : this(new SpecdeskClient(Environment.GetEnvironmentVariable("SPECDESK_URL") ?? "http://127.0.0.1:8731/")) { }

    public MainViewModel(SpecdeskClient specdesk)
    {
        Queue = new QueueViewModel(specdesk);
        Chat = new ChatViewModel(specdesk);
        Git = new GitViewModel(specdesk);
        Pages =
        [
            new NavItem("Queue", "tasks and the agent", Queue),
            new NavItem("Spec chat", "write a new spec", Chat),
            new NavItem("Git", "branch, changes, commits", Git),
        ];
        _current = Pages[0];

        // an approved spec lands in the queue: show it there, selected, ready to run
        Chat.SpecApproved += number =>
        {
            Current = Pages[0];
            Queue.Focus(number);
        };
    }
}