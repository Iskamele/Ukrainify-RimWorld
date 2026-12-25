using System.Text;

namespace Ukrainify
{
    /// <summary>
    /// Mods that filter messages compare them with the game's text and take {0} for "anything", but
    /// not {lookup: {0}; Case; 3} or {X_gender ? a : b}: those hold spaces. Such a construction
    /// becomes a plain {0}.
    /// </summary>
    public static class FilterText
    {
        public static string Simplify(string text)
        {
            if (text == null || text.IndexOf('{') < 0) return text;
            var result = new StringBuilder();
            for (int i = 0; i < text.Length; i++)
            {
                int end = text[i] == '{' ? Closing(text, i) : -1;
                if (end < 0)
                {
                    result.Append(text[i]);
                    continue;
                }
                var group = text.Substring(i, end - i + 1);
                result.Append(group.IndexOf(' ') < 0 ? group : "{0}");
                i = end;
            }
            return result.ToString();
        }

        /// <summary>index of the brace that closes the one at start, -1 if none does</summary>
        static int Closing(string text, int start)
        {
            int depth = 0;
            for (int i = start; i < text.Length; i++)
            {
                if (text[i] == '{') depth++;
                else if (text[i] == '}' && --depth == 0) return i;
            }
            return -1;
        }
    }
}
