using System;
using System.Diagnostics;
using System.IO;

namespace SpecdeskDesk.Services;

// Rebuilds the app from its source folder and opens the new build, so that a change can be seen without a manual restart.
// Windows PowerShell for now. Only offered when the source folder is found next to the running build.
public static class Restarter
{
    // desktop/bin/Release/net9.0/SpecdeskDesk.dll -> the folder with SpecdeskDesk.csproj, or null for an installed copy
    public static string? FindProject(string startFolder)
    {
        for (var dir = new DirectoryInfo(startFolder); dir is not null; dir = dir.Parent)
            if (File.Exists(Path.Combine(dir.FullName, "SpecdeskDesk.csproj"))) return dir.FullName;
        return null;
    }

    public static string BuildScript(int processId, string project, string dll) =>
        $"Wait-Process -Id {processId} -ErrorAction SilentlyContinue; " +
        $"dotnet build '{project}' -c Release; " +
        $"Start-Process dotnet -ArgumentList '\"{dll}\"'";

    // Starts the helper that waits for this process to end, builds and starts the new build; the caller then shuts the app down.
    public static bool Start(string project, string dll)
    {
        try
        {
            Process.Start(new ProcessStartInfo("powershell")
            {
                ArgumentList = { "-NoProfile", "-WindowStyle", "Minimized", "-Command", BuildScript(Environment.ProcessId, project, dll) },
                UseShellExecute = true,
            });
            return true;
        }
        catch (Exception)
        {
            return false;
        }
    }
}