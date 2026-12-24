using System;
using System.Collections.Generic;

namespace Ukrainify
{
    /// <summary>
    /// The game writes the word for a believer with a capital ("the Cannibals fled"). In Ukrainian
    /// it is a common noun, unless it is made of a deity's name.
    /// </summary>
    public static class Believer
    {
        public static string Lower(string word, IEnumerable<string> deities)
        {
            if (string.IsNullOrEmpty(word)) return word;
            foreach (var deity in deities)
                if (!string.IsNullOrEmpty(deity) && word.StartsWith(deity, StringComparison.Ordinal)) return word;
            return char.ToLowerInvariant(word[0]) + word.Substring(1);
        }
    }
}
