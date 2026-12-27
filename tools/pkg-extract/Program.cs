// Copyright (C) 2026 PS5 on Batocera
// SPDX-License-Identifier: GPL-2.0-or-later
//
// ps5-pkg-extract: unpacks a fake (fpkg) PS4 or PS5 package, game, update or DLC, into a folder,
// with SharpEmu's package reader (https://github.com/sharpemu/sharpemu, GPL-2.0-or-later).
// Retail packages are encrypted with the console's keys and cannot be read.
//
//   ps5-pkg-extract info <file.pkg>               one line of JSON about the package; "readable" is false
//                                                 when its files cannot be read: a retail package, or a DLC
//                                                 that is only a licence (an unlocker)
//   ps5-pkg-extract extract <file.pkg> <folder>   "@@progress <percent>" lines while it writes
//
// Exit codes: 0 done, 1 failed, 2 wrong arguments, 3 not a package this can read (retail or damaged).

using System.Text.Json;
using SharpEmu.HLE.FileSystem.Pkg;

static int Fail(int code, string text)
{
    Console.Error.WriteLine(text);
    return code;
}

if (args.Length < 2 || (args[0] == "extract" && args.Length != 3) || (args[0] != "info" && args[0] != "extract"))
{
    return Fail(2, "Usage: ps5-pkg-extract info <file.pkg> | ps5-pkg-extract extract <file.pkg> <folder>");
}

var path = Path.GetFullPath(args[1]);
if (!File.Exists(path))
{
    return Fail(2, $"Package not found: {path}");
}

IGamePackage package;
try
{
    // the info-only reader also opens packages whose files cannot be read, for their ids and title
    package = args[0] == "info" ? GamePackage.OpenInfo(path) : GamePackage.Open(path);
}
catch (Exception error) when (error is IOException or InvalidDataException or UnauthorizedAccessException or NotSupportedException)
{
    return Fail(3, $"This package cannot be read: {error.Message}");
}

using (package)
{
    if (args[0] == "info")
    {
        long size = 0;
        string? reason = null;
        try
        {
            size = package.GetInstalledSize();
        }
        catch (Exception error) when (error is IOException or InvalidDataException or NotSupportedException
                                      or InvalidOperationException)
        {
            reason = error.Message;
        }

        Console.WriteLine(JsonSerializer.Serialize(new Dictionary<string, object?>
        {
            ["contentId"] = package.ContentId,
            ["titleId"] = package.TitleId,
            ["title"] = package.Title,
            ["category"] = package.Category,
            ["game"] = package.IsGameApplication,
            ["label"] = package.EntitlementLabel,
            ["size"] = size,
            ["readable"] = reason is null,
            ["reason"] = reason,
        }));
        return 0;
    }

    var destination = Path.GetFullPath(args[2]);
    var last = -1;
    var progress = new Progress(report =>
    {
        var percent = report.BytesTotal == 0 ? 100 : (int)(report.BytesDone * 100 / report.BytesTotal);
        if (percent != last)
        {
            last = percent;
            Console.WriteLine($"@@progress {percent}");
        }
    });
    try
    {
        package.Extract(destination, progress);
    }
    catch (Exception error) when (error is InvalidDataException or NotSupportedException)
    {
        return Fail(3, $"This package is encrypted (a retail package) or damaged: {error.Message}");
    }
    catch (Exception error) when (error is IOException or UnauthorizedAccessException)
    {
        return Fail(1, $"Unpacking failed: {error.Message}");
    }

    Console.WriteLine("@@progress 100");
    return 0;
}

// Reports on the extracting thread, so the lines come out in order.
sealed class Progress(Action<PkgExtractProgress> handler) : IProgress<PkgExtractProgress>
{
    public void Report(PkgExtractProgress value) => handler(value);
}
