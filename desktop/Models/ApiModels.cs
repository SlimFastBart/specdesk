using System.Collections.Generic;
using System.Text.Json.Serialization;

namespace SpecdeskDesk.Models;

// JSON of the specdesk server routes; the source is specdesk/api.py.
public sealed record TaskDto(
    [property: JsonPropertyName("number")] string Number,
    [property: JsonPropertyName("title")] string Title,
    [property: JsonPropertyName("status")] string Status,
    [property: JsonPropertyName("model")] string Model,
    [property: JsonPropertyName("turns")] int? Turns,
    [property: JsonPropertyName("verdict")] string? Verdict)
{
    // true while the agent works on this task (the spec file still says todo then)
    public bool Running { get; init; }

    // What the badge shows: "running" now, else the verdict of the last run, else the queue status.
    public string Badge => Running ? "running" : (Verdict ?? Status).ToLowerInvariant();
}

public sealed record AgentDto(
    [property: JsonPropertyName("state")] string State,
    [property: JsonPropertyName("job")] string? Job,
    [property: JsonPropertyName("time")] string? Time,
    [property: JsonPropertyName("outcome")] string? Outcome);

public sealed record JobRunDto(
    [property: JsonPropertyName("job")] string Job,
    [property: JsonPropertyName("seconds")] double? Seconds,
    [property: JsonPropertyName("outcome")] string? Outcome);
public sealed record TaskDetailDto(
    [property: JsonPropertyName("spec")] string Spec,
    [property: JsonPropertyName("report")] string? Report);

public sealed record ConversationDto(
    [property: JsonPropertyName("id")] int Id,
    [property: JsonPropertyName("title")] string Title,
    [property: JsonPropertyName("messages")] int Messages);

public sealed record MessageDto(
    [property: JsonPropertyName("role")] string Role,
    [property: JsonPropertyName("text")] string Text);

public sealed record ConversationDetailDto(
    [property: JsonPropertyName("id")] int Id,
    [property: JsonPropertyName("messages")] List<MessageDto> Messages);

public sealed record DraftDto(
    [property: JsonPropertyName("id")] int Id,
    [property: JsonPropertyName("markdown")] string Markdown,
    [property: JsonPropertyName("problems")] List<string> Problems,
    [property: JsonPropertyName("status")] string Status);

// The git routes (specdesk/gitops.py).
public sealed record GitFileDto(
    [property: JsonPropertyName("path")] string Path,
    [property: JsonPropertyName("status")] string Status,
    [property: JsonPropertyName("staged")] bool Staged);

public sealed record GitStateDto(
    [property: JsonPropertyName("branch")] string Branch,
    [property: JsonPropertyName("upstream")] string? Upstream,
    [property: JsonPropertyName("ahead")] int Ahead,
    [property: JsonPropertyName("behind")] int Behind,
    [property: JsonPropertyName("files")] List<GitFileDto> Files,
    [property: JsonPropertyName("branches")] List<string> Branches,
    [property: JsonPropertyName("root")] string? Root = null,
    [property: JsonPropertyName("stashes")] int Stashes = 0);

public sealed record GitCommitDto(
    [property: JsonPropertyName("sha")] string Sha,
    [property: JsonPropertyName("subject")] string Subject,
    [property: JsonPropertyName("author")] string Author,
    [property: JsonPropertyName("when")] string When,
    [property: JsonPropertyName("task")] string? Task = null);

public sealed record GitMergePreviewDto(
    [property: JsonPropertyName("branch")] string Branch,
    [property: JsonPropertyName("commits")] List<GitCommitDto> Commits,
    [property: JsonPropertyName("files")] List<GitFileDto> Files,
    [property: JsonPropertyName("can_merge")] bool CanMerge,
    [property: JsonPropertyName("conflicts")] List<string> Conflicts);
