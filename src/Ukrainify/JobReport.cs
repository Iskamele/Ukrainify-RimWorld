using System.Text.RegularExpressions;

namespace Ukrainify
{
    /// <summary>
    /// "Hauling TargetA." The game resolves {lookup: ...} first and puts the target's label in
    /// afterwards, so a declined target never declines. This puts the label inside the lookup
    /// before the game starts. Pure, so it is tested outside the game.
    /// </summary>
    public static class JobReport
    {
        static readonly Regex Lookup = new Regex(@"\{lookup:(\s*)Target([ABC])(\s*;[^{}]*)\}", RegexOptions.Compiled);

        public static string Expand(string text, string a, string b, string c)
        {
            if (text == null || !text.Contains("{lookup:")) return text;
            return Lookup.Replace(text, m =>
            {
                var target = m.Groups[2].Value;
                var label = target == "A" ? a : target == "B" ? b : c;
                if (string.IsNullOrEmpty(label) || label.IndexOfAny(new[] { ';', '{', '}' }) >= 0)
                    return "Target" + target;
                return "{lookup:" + m.Groups[1].Value + label + m.Groups[3].Value + "}";
            });
        }
    }
}
