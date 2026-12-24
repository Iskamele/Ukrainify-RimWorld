using System.Text.RegularExpressions;

namespace Ukrainify
{
    /// <summary>
    /// ↑ in a rule means that the next letter is a capital: "Океан ↑[WordTribal]" → «Океан Нотгалла».
    /// The game's grammar glues names from lower-case syllables and has no way to say so.
    /// </summary>
    public static class CapitalMark
    {
        static readonly Regex Mark = new Regex(@"↑+([^\w↑]*)(\w?)", RegexOptions.Compiled);

        public static string Apply(string text) =>
            text == null || text.IndexOf('↑') < 0 ? text : Mark.Replace(text, m => m.Groups[1].Value + m.Groups[2].Value.ToUpperInvariant());
    }
}
