using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Xml.Linq;

namespace Ukrainify
{
    /// <summary>One set's translation as build.py writes it into Sets/&lt;set&gt;/.</summary>
    public sealed class SetData
    {
        public Dictionary<string, string> Keyed { get; } = new Dictionary<string, string>();
        public List<(string Type, string Path, string Text)> Defs { get; } = new List<(string, string, string)>();
        public List<(string Type, string Path, List<string> Items)> Lists { get; } = new List<(string, string, List<string>)>();
        /// <summary>label (lower case) → six singular case forms, Case.txt order</summary>
        public Dictionary<string, string[]> Case { get; } = new Dictionary<string, string[]>();
        /// <summary>label (lower case) → its nominative and genitive plural</summary>
        public Dictionary<string, string[]> Plurals { get; } = new Dictionary<string, string[]>();
        /// <summary>label (lower case) → Male, Female, Neuter or Plural</summary>
        public Dictionary<string, string> Genders { get; } = new Dictionary<string, string>();

        /// <summary>word list the grammar draws from (Words/Nouns/Animals) → its words</summary>
        public Dictionary<string, List<string>> Strings { get; } = new Dictionary<string, List<string>>();

        /// <summary>a mod's set, not the game's</summary>
        public bool IsMod { get; set; }

        public static readonly string[] GenderNames = { "Male", "Female", "Neuter", "Plural" };

        /// <summary>the two characters \n become a line break, as the game does when it reads language files</summary>
        public static string Unescape(string text) => text.Replace("\\n", "\n");

        /// <summary>1 граната, 3 гранати, 7 гранат; a negative count means the number is not known</summary>
        public static string ForCount(string singular, string[] plural, int count)
        {
            if (count < 0) return plural[0];
            int units = count % 10, tens = count % 100;
            if (tens < 11 || tens > 14)
            {
                if (units == 1) return singular;
                if (units >= 2 && units <= 4) return plural[0];
            }
            return plural[1];
        }

        /// <summary>null when the word is not known; of «Ерун-адепт» the last part is enough</summary>
        public string Pluralize(string word, int count)
        {
            int tail = 0;
            if (!Plurals.TryGetValue(word.ToLowerInvariant(), out var plural))
            {
                tail = word.LastIndexOf('-') + 1;
                if (tail == 0 || !Plurals.TryGetValue(word.Substring(tail).ToLowerInvariant(), out plural)) return null;
            }
            var form = ForCount(word.Substring(tail), plural, count);
            if (tail < word.Length && char.IsUpper(word[tail])) form = char.ToUpperInvariant(form[0]) + form.Substring(1);
            return word.Substring(0, tail) + form;
        }

        public static SetData Load(string dir)
        {
            var data = new SetData();
            var keyed = Path.Combine(dir, "Keyed.xml");
            if (File.Exists(keyed))
                foreach (var li in XDocument.Load(keyed).Root.Elements("li"))
                    data.Keyed[(string)li.Attribute("k")] = Unescape(li.Value);

            var defs = Path.Combine(dir, "DefInjected.xml");
            if (File.Exists(defs))
                foreach (var li in XDocument.Load(defs).Root.Elements("li"))
                {
                    string type = (string)li.Attribute("t"), path = (string)li.Attribute("p");
                    var items = li.Elements("v").ToList();
                    if (items.Count > 0)
                        data.Lists.Add((type, path, items.Select(v => Unescape(v.Value)).ToList()));
                    else
                        data.Defs.Add((type, path, Unescape(li.Value)));
                }

            var strings = Path.Combine(dir, "Strings.xml");
            if (File.Exists(strings))
                foreach (var li in XDocument.Load(strings).Root.Elements("li"))
                    data.Strings[(string)li.Attribute("f")] = li.Elements("v").Select(v => v.Value).ToList();

            var casePath = Path.Combine(dir, "Case.txt");
            if (File.Exists(casePath))
                foreach (var line in File.ReadAllLines(casePath))
                {
                    var cells = line.Split(';');
                    if (cells.Length == 7)
                        data.Case[cells[0].Trim().ToLowerInvariant()] = cells.Skip(1).Select(c => c.Trim()).ToArray();
                }

            var plural = Path.Combine(dir, "Plural.txt");
            if (File.Exists(plural))
                foreach (var line in File.ReadAllLines(plural))
                {
                    var cells = line.Split(';');
                    if (cells.Length == 3)
                        data.Plurals[cells[0].Trim().ToLowerInvariant()] = cells.Skip(1).Select(c => c.Trim()).ToArray();
                }

            foreach (var gender in GenderNames)
            {
                var file = Path.Combine(dir, "Gender", gender + ".txt");
                if (!File.Exists(file)) continue;
                foreach (var line in File.ReadAllLines(file))
                    if (line.Trim().Length > 0)
                        data.Genders[line.Trim().ToLowerInvariant()] = gender;
            }
            return data;
        }
    }
}
