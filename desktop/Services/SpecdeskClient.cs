using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Net.Http;
using System.Net.Http.Json;
using System.Runtime.CompilerServices;
using System.Text.Json;
using System.Text.Json.Serialization;
using System.Threading;
using System.Threading.Tasks;
using SpecdeskDesk.Models;

namespace SpecdeskDesk.Services;

// Client for the local specdesk server: queue, agent state and the spec chat.
public sealed class SpecdeskClient : IDisposable
{
    private readonly HttpClient _http;
    // a chat turn can run for minutes, so the streaming client has no timeout
    private readonly HttpClient _stream;

    public SpecdeskClient(string baseUrl)
    {
        _http = new HttpClient { BaseAddress = new Uri(baseUrl), Timeout = TimeSpan.FromSeconds(5) };
        _stream = new HttpClient { BaseAddress = new Uri(baseUrl), Timeout = Timeout.InfiniteTimeSpan };
    }

    public async Task<IReadOnlyList<TaskDto>> GetTasksAsync(CancellationToken ct = default) =>
        (await _http.GetFromJsonAsync<TasksEnvelope>("api/tasks", ct))?.Tasks ?? [];

    public async Task<AgentDto> GetAgentAsync(CancellationToken ct = default) =>
        await _http.GetFromJsonAsync<AgentDto>("api/agent", ct) ?? new AgentDto("unknown", null, null, null);

    public async Task<IReadOnlyList<JobRunDto>> GetHistoryAsync(CancellationToken ct = default) =>
        (await _http.GetFromJsonAsync<HistoryEnvelope>("api/history", ct))?.Runs ?? [];

    public async Task<TaskDetailDto?> GetTaskDetailAsync(string number, CancellationToken ct = default) =>
        await _http.GetFromJsonAsync<TaskDetailDto>($"api/tasks/{number}", ct);

    // Queue a todo task for the spec-forge watcher; throws on 404/409.
    // A comment is added to the spec as feedback for this run.
    public async Task RunTaskAsync(string number, string? comment = null, CancellationToken ct = default)
    {
        using var response = string.IsNullOrWhiteSpace(comment)
            ? await _http.PostAsync($"api/tasks/{number}/run", null, ct)
            : await _http.PostAsJsonAsync($"api/tasks/{number}/run", new { comment }, ct);
        await ThrowWithDetail(response);
    }

    // The person looked at a result that needed a look and accepts it.
    public async Task AcceptTaskAsync(string number, CancellationToken ct = default)
    {
        using var response = await _http.PostAsync($"api/tasks/{number}/accept", null, ct);
        await ThrowWithDetail(response);
    }

    public async Task<IReadOnlyList<ConversationDto>> ListConversationsAsync(CancellationToken ct = default) =>
        await _http.GetFromJsonAsync<List<ConversationDto>>("api/conversations", ct) ?? [];

    public async Task<ConversationDetailDto?> GetConversationAsync(int id, CancellationToken ct = default) =>
        await _http.GetFromJsonAsync<ConversationDetailDto>($"api/conversations/{id}", ct);

    // The newest draft of a conversation, or null when it has none (404).
    public async Task<DraftDto?> GetDraftAsync(int id, CancellationToken ct = default)
    {
        using var response = await _http.GetAsync($"api/conversations/{id}/draft", ct);
        return response.IsSuccessStatusCode ? await response.Content.ReadFromJsonAsync<DraftDto>(ct) : null;
    }

    public async Task RenameConversationAsync(int id, string title, CancellationToken ct = default)
    {
        using var response = await _http.PatchAsJsonAsync($"api/conversations/{id}", new { title }, ct);
        await ThrowWithDetail(response);
    }

    public async Task DeleteConversationAsync(int id, CancellationToken ct = default)
    {
        using var response = await _http.DeleteAsync($"api/conversations/{id}", ct);
        await ThrowWithDetail(response);
    }

    public async Task<int> CreateConversationAsync(string title = "", CancellationToken ct = default)
    {
        using var response = await _http.PostAsJsonAsync("api/conversations", new { title }, ct);
        await ThrowWithDetail(response);
        var created = await response.Content.ReadFromJsonAsync<CreatedConversation>(ct);
        return created!.Id;
    }

    // Sends one chat message and yields the server-sent events of the answer.
    public async IAsyncEnumerable<ServerEvent> SendMessageAsync(
        int conversationId, string text, IReadOnlyList<(string Name, byte[] Data)>? images = null,
        [EnumeratorCancellation] CancellationToken ct = default)
    {
        var pictures = (images ?? []).Select(i => new { name = i.Name, data = Convert.ToBase64String(i.Data) }).ToArray();
        using var request = new HttpRequestMessage(HttpMethod.Post, $"api/conversations/{conversationId}/messages")
        {
            Content = JsonContent.Create(new { text, images = pictures }),
        };
        using var response = await _stream.SendAsync(request, HttpCompletionOption.ResponseHeadersRead, ct);
        await ThrowWithDetail(response);
        using var reader = new StreamReader(await response.Content.ReadAsStreamAsync(ct));

        string? name = null;
        while (await reader.ReadLineAsync(ct) is { } line)
        {
            if (line.StartsWith("event: ")) name = line[7..];
            else if (line.StartsWith("data: ") && name is not null)
            {
                yield return new ServerEvent(name, JsonDocument.Parse(line[6..]).RootElement.Clone());
                name = null;
            }
        }
    }

    public async Task<string> ApproveDraftAsync(int conversationId, int draftId, CancellationToken ct = default)
    {
        using var response = await _http.PostAsJsonAsync(
            $"api/conversations/{conversationId}/draft/approve", new { draft_id = draftId }, ct);
        await ThrowWithDetail(response);
        var approved = await response.Content.ReadFromJsonAsync<Approved>(ct);
        return approved!.Number;
    }

    public async Task RejectDraftAsync(int conversationId, CancellationToken ct = default)
    {
        using var response = await _http.PostAsync($"api/conversations/{conversationId}/draft/reject", null, ct);
        await ThrowWithDetail(response);
    }

    // The server answers errors as {"detail": "..."}; surface that text.
    private static async Task ThrowWithDetail(HttpResponseMessage response)
    {
        if (response.IsSuccessStatusCode) return;
        var body = await response.Content.ReadAsStringAsync();
        throw new HttpRequestException($"{(int)response.StatusCode}: {body}");
    }

    // ---- git: the Git tab. Failures throw HttpRequestException with git's own words.

    public async Task<GitStateDto> GetGitAsync(CancellationToken ct = default)
    {
        using var response = await _http.GetAsync("api/git", ct);
        await ThrowWithGitDetail(response);
        return (await response.Content.ReadFromJsonAsync<GitStateDto>(ct))!;
    }

    public async Task<IReadOnlyList<GitCommitDto>> GetGitLogAsync(string query = "", string author = "", string path = "",
        bool agentOnly = false, CancellationToken ct = default)
    {
        var args = $"q={Uri.EscapeDataString(query)}&author={Uri.EscapeDataString(author)}&path={Uri.EscapeDataString(path)}&agent={(agentOnly ? "true" : "false")}";
        using var response = await _http.GetAsync($"api/git/log?{args}", ct);
        await ThrowWithGitDetail(response);
        return (await response.Content.ReadFromJsonAsync<GitLogEnvelope>(ct))?.Commits ?? [];
    }

    public async Task<string> GetGitDiffAsync(string path, string? sha = null, CancellationToken ct = default)
    {
        var query = $"path={Uri.EscapeDataString(path)}" + (sha is null ? "" : $"&sha={sha}");
        using var response = await _http.GetAsync($"api/git/diff?{query}", ct);
        await ThrowWithGitDetail(response);
        return (await response.Content.ReadFromJsonAsync<GitDiffEnvelope>(ct))?.Diff ?? "";
    }

    // the server cleans the name (spaces become dashes) and answers with the name it made
    public async Task<string> GitNewBranchAsync(string name)
    {
        using var response = await _http.PostAsJsonAsync("api/git/branch", new { name });
        await ThrowWithGitDetail(response);
        return (await response.Content.ReadFromJsonAsync<GitBranchEnvelope>())?.Branch ?? name;
    }

    public async Task<IReadOnlyList<GitFileDto>> GetGitCommitFilesAsync(string sha, CancellationToken ct = default)
    {
        using var response = await _http.GetAsync($"api/git/commits/{sha}/files", ct);
        await ThrowWithGitDetail(response);
        return (await response.Content.ReadFromJsonAsync<GitFilesEnvelope>(ct))?.Files ?? [];
    }
    public async Task<GitMergePreviewDto> GetGitMergePreviewAsync(string branch, CancellationToken ct = default)
    {
        using var response = await _http.GetAsync($"api/git/merge-preview?branch={Uri.EscapeDataString(branch)}", ct);
        await ThrowWithGitDetail(response);
        return (await response.Content.ReadFromJsonAsync<GitMergePreviewDto>(ct))!;
    }

    public Task GitMergeAsync(string name) => GitPostAsync("api/git/merge", new { name }, _http);

    public Task GitDiscardAsync(string path) => GitPostAsync("api/git/discard", new { path }, _http);
    public Task GitStashAsync(string name) => GitPostAsync("api/git/stash", new { name }, _http);
    public Task GitStashPopAsync() => GitPostAsync("api/git/stash/pop", null, _http);

    public async Task<string> GetGitFileAsync(string path, string? sha = null, CancellationToken ct = default)
    {
        var query = $"path={Uri.EscapeDataString(path)}" + (sha is null ? "" : $"&sha={sha}");
        using var response = await _http.GetAsync($"api/git/file?{query}", ct);
        await ThrowWithGitDetail(response);
        return (await response.Content.ReadFromJsonAsync<GitFileEnvelope>(ct))?.Content ?? "";
    }

    public async Task<IReadOnlyList<GitCommitDto>> GetTaskCommitsAsync(string number, CancellationToken ct = default)
    {
        using var response = await _http.GetAsync($"api/tasks/{Uri.EscapeDataString(number)}/commits", ct);
        if (!response.IsSuccessStatusCode) return [];
        return (await response.Content.ReadFromJsonAsync<GitLogEnvelope>(ct))?.Commits ?? [];
    }

    public Task GitCheckoutAsync(string name) => GitPostAsync("api/git/checkout", new { name }, _http);
    public Task GitCommitAsync(IEnumerable<string> paths, string summary, string description) =>
        GitPostAsync("api/git/commit", new { paths, summary, description }, _http);
    public Task GitRevertAsync(string sha) => GitPostAsync("api/git/revert", new { sha }, _http);
    // pull and push talk to the network, so they have no timeout
    public Task GitPullAsync() => GitPostAsync("api/git/pull", null, _stream);
    public Task GitPushAsync() => GitPostAsync("api/git/push", null, _stream);

    private static async Task GitPostAsync(string route, object? body, HttpClient http)
    {
        using var response = body is null ? await http.PostAsync(route, null) : await http.PostAsJsonAsync(route, body);
        await ThrowWithGitDetail(response);
    }

    // the server answers {"detail": "..."}; show only the detail
    private static async Task ThrowWithGitDetail(HttpResponseMessage response)
    {
        if (response.IsSuccessStatusCode) return;
        var body = await response.Content.ReadAsStringAsync();
        try
        {
            using var json = JsonDocument.Parse(body);
            if (json.RootElement.TryGetProperty("detail", out var detail) && detail.ValueKind == JsonValueKind.String)
                body = detail.GetString() ?? body;
        }
        catch (JsonException) { }
        throw new HttpRequestException(body);
    }

    private sealed record GitLogEnvelope([property: JsonPropertyName("commits")] List<GitCommitDto> Commits);
    private sealed record GitBranchEnvelope([property: JsonPropertyName("branch")] string Branch);
    private sealed record GitFilesEnvelope([property: JsonPropertyName("files")] List<GitFileDto> Files);
    private sealed record GitFileEnvelope([property: JsonPropertyName("content")] string Content);
    private sealed record GitDiffEnvelope([property: JsonPropertyName("diff")] string Diff);
    private sealed record TasksEnvelope([property: JsonPropertyName("tasks")] List<TaskDto> Tasks);
    private sealed record HistoryEnvelope([property: JsonPropertyName("runs")] List<JobRunDto> Runs);
    private sealed record CreatedConversation([property: JsonPropertyName("id")] int Id);
    private sealed record Approved([property: JsonPropertyName("number")] string Number);

    public void Dispose()
    {
        _http.Dispose();
        _stream.Dispose();
    }
}

// One server-sent event: its name and JSON data.
public sealed record ServerEvent(string Name, JsonElement Data);