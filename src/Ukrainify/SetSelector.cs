using System;
using System.Collections.Generic;
using System.Linq;

namespace Ukrainify
{
    /// <summary>A translation set shipped with the mod: core, a DLC or a mod.</summary>
    public record SetInfo(string Id, string PackageId, string Name = null, bool IsMod = false);

    /// <summary>Which sets to apply. Pure, so it is tested outside the game.</summary>
    public static class SetSelector
    {
        public const string UkrainianPrefix = "Ukrainian";

        public static IReadOnlyList<string> Select(
            IEnumerable<SetInfo> available,
            Func<string, bool> isActive,
            bool enabled,
            IReadOnlyDictionary<string, bool> sets,
            string languageFolder)
        {
            if (!enabled || languageFolder == null || !languageFolder.StartsWith(UkrainianPrefix, StringComparison.Ordinal))
                return Array.Empty<string>();
            return available
                .Where(s => isActive(s.PackageId))
                .Where(s => !sets.TryGetValue(s.Id, out var on) || on)
                .Select(s => s.Id)
                .ToList();
        }
    }
}
