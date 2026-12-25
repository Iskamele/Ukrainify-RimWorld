using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Xml.Linq;

namespace Ukrainify
{
    /// <summary>The sets a build holds, as build.py describes them in Sets/&lt;id&gt;/set.xml.</summary>
    public static class SetCatalog
    {
        static readonly string[] Game = { "core", "royalty", "ideology", "biotech", "anomaly", "odyssey" };

        /// <summary>the game and its expansions in their order, then mods by name</summary>
        public static IReadOnlyList<SetInfo> Read(string setsDir)
        {
            if (!Directory.Exists(setsDir)) return Array.Empty<SetInfo>();
            return Directory.GetDirectories(setsDir)
                .Select(dir => Path.Combine(dir, "set.xml")).Where(File.Exists)
                .Select(file => XDocument.Load(file).Root)
                .Select(x => (string)x.Element("id") is string id
                    ? new SetInfo(id, (string)x.Element("packageId"), (string)x.Element("name") ?? id, !Game.Contains(id)) : null)
                .Where(s => s?.PackageId != null)
                .OrderBy(s => s.IsMod ? Game.Length : Array.IndexOf(Game, s.Id)).ThenBy(s => s.Name, StringComparer.OrdinalIgnoreCase)
                .ToList();
        }
    }
}
